"""
Classification Types Service

Manages classification types (visa, general_content, custom types).
Users can define new types without code changes.
"""

from typing import List, Optional, Dict
from shared.models import ClassificationType, SchemaTemplate


class ClassificationTypeManager:
    """
    Manager for classification types.
    
    Handles CRUD operations and relationships with schema templates.
    """
    
    def __init__(self, db=None):
        """
        Initialize the manager.
        
        Args:
            db: Database instance (optional, creates new if not provided)
        """
        if db is None:
            from shared.database import Database
            db = Database()
        self.db = db
    
    def get_all_types(self, active_only: bool = True) -> List[ClassificationType]:
        """
        Get all classification types.
        
        Args:
            active_only: If True, only return active types
            
        Returns:
            List of ClassificationType objects
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            if active_only:
                result = conn.execute(text("""
                    SELECT * FROM classification_types 
                    WHERE is_active = TRUE 
                    ORDER BY is_system DESC, type_name
                """))
            else:
                result = conn.execute(text("""
                    SELECT * FROM classification_types 
                    ORDER BY is_system DESC, type_name
                """))
            
            rows = [dict(row._mapping) for row in result.fetchall()]
            return [ClassificationType.from_db_row(row) for row in rows]
    
    def get_type(self, type_id: str) -> Optional[ClassificationType]:
        """
        Get a specific classification type.
        
        Args:
            type_id: The type identifier
            
        Returns:
            ClassificationType or None if not found
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM classification_types WHERE type_id = :type_id
            """), {'type_id': type_id})
            
            row = result.fetchone()
            if row:
                return ClassificationType.from_db_row(dict(row._mapping))
            return None
    
    def create_type(
        self,
        type_id: str,
        type_name: str,
        default_template_id: str = None,
        description: str = "",
        icon: str = "📄",
        color: str = "#808080",
        is_system: bool = False,
        metadata: Dict = None
    ) -> ClassificationType:
        """
        Create a new classification type.
        
        Args:
            type_id: Unique identifier (e.g., 'job_posting')
            type_name: Display name (e.g., 'Job Postings')
            default_template_id: Default schema template to use
            description: Type description
            icon: Emoji or icon
            color: Color for UI
            is_system: If True, cannot be deleted
            metadata: Additional metadata
            
        Returns:
            Created ClassificationType
        """
        from sqlalchemy import text
        import json
        
        with self.db.get_connection() as conn:
            conn.execute(text("""
                INSERT INTO classification_types 
                (type_id, type_name, default_template_id, description, icon, color, is_system, is_active, metadata)
                VALUES (:type_id, :type_name, :default_template_id, :description, :icon, :color, :is_system, TRUE, :metadata)
            """), {
                'type_id': type_id,
                'type_name': type_name,
                'default_template_id': default_template_id,
                'description': description,
                'icon': icon,
                'color': color,
                'is_system': is_system,
                'metadata': json.dumps(metadata or {})
            })
        
        return self.get_type(type_id)
    
    def update_type(
        self,
        type_id: str,
        type_name: str = None,
        default_template_id: str = None,
        description: str = None,
        icon: str = None,
        color: str = None,
        is_active: bool = None
    ) -> Optional[ClassificationType]:
        """
        Update an existing classification type.
        
        Args:
            type_id: Type to update
            Other args: Fields to update (None = don't change)
            
        Returns:
            Updated ClassificationType or None if not found
        """
        from sqlalchemy import text
        
        # Build dynamic update query
        updates = []
        params = {'type_id': type_id}
        
        if type_name is not None:
            updates.append("type_name = :type_name")
            params['type_name'] = type_name
        if default_template_id is not None:
            updates.append("default_template_id = :default_template_id")
            params['default_template_id'] = default_template_id
        if description is not None:
            updates.append("description = :description")
            params['description'] = description
        if icon is not None:
            updates.append("icon = :icon")
            params['icon'] = icon
        if color is not None:
            updates.append("color = :color")
            params['color'] = color
        if is_active is not None:
            updates.append("is_active = :is_active")
            params['is_active'] = is_active
        
        if not updates:
            return self.get_type(type_id)
        
        with self.db.get_connection() as conn:
            conn.execute(text(f"""
                UPDATE classification_types 
                SET {', '.join(updates)}
                WHERE type_id = :type_id
            """), params)
        
        return self.get_type(type_id)
    
    def delete_type(self, type_id: str) -> bool:
        """
        Delete a classification type.
        
        System types cannot be deleted - they are deactivated instead.
        
        Args:
            type_id: Type to delete
            
        Returns:
            True if deleted/deactivated, False if not found
        """
        from sqlalchemy import text
        
        type_obj = self.get_type(type_id)
        if not type_obj:
            return False
        
        with self.db.get_connection() as conn:
            if type_obj.is_system:
                # Deactivate system types instead of deleting
                conn.execute(text("""
                    UPDATE classification_types 
                    SET is_active = FALSE 
                    WHERE type_id = :type_id
                """), {'type_id': type_id})
            else:
                # Check for dependent data
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM classified_data 
                    WHERE classification_type = :type_id
                """), {'type_id': type_id})
                count = result.fetchone()[0]
                
                if count > 0:
                    # Deactivate if has data
                    conn.execute(text("""
                        UPDATE classification_types 
                        SET is_active = FALSE 
                        WHERE type_id = :type_id
                    """), {'type_id': type_id})
                else:
                    # Safe to delete
                    conn.execute(text("""
                        DELETE FROM classification_types 
                        WHERE type_id = :type_id
                    """), {'type_id': type_id})
        
        return True
    
    def get_templates_for_type(self, type_id: str) -> List[SchemaTemplate]:
        """
        Get all schema templates for a classification type.
        
        Args:
            type_id: The classification type
            
        Returns:
            List of SchemaTemplate objects
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM classification_schema_templates 
                WHERE classification_type = :type_id AND is_active = TRUE
                ORDER BY version DESC
            """), {'type_id': type_id})
            
            rows = [dict(row._mapping) for row in result.fetchall()]
            return [SchemaTemplate.from_db_row(row) for row in rows]
    
    def get_type_stats(self, type_id: str) -> Dict:
        """
        Get statistics for a classification type.
        
        Args:
            type_id: The classification type
            
        Returns:
            Dict with stats
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            # Total items
            result = conn.execute(text("""
                SELECT COUNT(*) FROM classified_data 
                WHERE classification_type = :type_id AND is_latest = TRUE
            """), {'type_id': type_id})
            total = result.fetchone()[0]
            
            # Items by country
            result = conn.execute(text("""
                SELECT country, COUNT(*) as count 
                FROM classified_data 
                WHERE classification_type = :type_id AND is_latest = TRUE
                GROUP BY country
                ORDER BY count DESC
            """), {'type_id': type_id})
            by_country = {row[0]: row[1] for row in result.fetchall()}
            
            # Items by template
            result = conn.execute(text("""
                SELECT schema_template_id, COUNT(*) as count 
                FROM classified_data 
                WHERE classification_type = :type_id AND is_latest = TRUE
                GROUP BY schema_template_id
            """), {'type_id': type_id})
            by_template = {row[0]: row[1] for row in result.fetchall()}
            
            # Templates count
            result = conn.execute(text("""
                SELECT COUNT(*) FROM classification_schema_templates 
                WHERE classification_type = :type_id AND is_active = TRUE
            """), {'type_id': type_id})
            template_count = result.fetchone()[0]
            
            return {
                'total_items': total,
                'by_country': by_country,
                'by_template': by_template,
                'template_count': template_count
            }
