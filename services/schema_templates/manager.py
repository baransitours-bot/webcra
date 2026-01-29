"""
Schema Templates Service

Manages schema templates for data extraction.
Templates define what fields the LLM should extract.
"""

from typing import List, Optional, Dict, Tuple
import json
from shared.models import SchemaTemplate


class SchemaTemplateManager:
    """
    Manager for schema templates.
    
    Handles CRUD operations and validation of data against templates.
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
    
    def get_all_templates(self, active_only: bool = True) -> List[SchemaTemplate]:
        """
        Get all schema templates.
        
        Args:
            active_only: If True, only return active templates
            
        Returns:
            List of SchemaTemplate objects
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            if active_only:
                result = conn.execute(text("""
                    SELECT * FROM classification_schema_templates 
                    WHERE is_active = TRUE 
                    ORDER BY classification_type, template_name
                """))
            else:
                result = conn.execute(text("""
                    SELECT * FROM classification_schema_templates 
                    ORDER BY classification_type, template_name
                """))
            
            rows = [dict(row._mapping) for row in result.fetchall()]
            return [SchemaTemplate.from_db_row(row) for row in rows]
    
    def get_templates_by_type(self, classification_type: str, active_only: bool = True) -> List[SchemaTemplate]:
        """
        Get all templates for a specific classification type.
        
        Args:
            classification_type: The type to filter by
            active_only: If True, only return active templates
            
        Returns:
            List of SchemaTemplate objects
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            query = """
                SELECT * FROM classification_schema_templates 
                WHERE classification_type = :classification_type
            """
            if active_only:
                query += " AND is_active = TRUE"
            query += " ORDER BY version DESC"
            
            result = conn.execute(text(query), {'classification_type': classification_type})
            rows = [dict(row._mapping) for row in result.fetchall()]
            return [SchemaTemplate.from_db_row(row) for row in rows]
    
    def get_template(self, template_id: str) -> Optional[SchemaTemplate]:
        """
        Get a specific schema template.
        
        Args:
            template_id: The template identifier
            
        Returns:
            SchemaTemplate or None if not found
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT * FROM classification_schema_templates WHERE template_id = :template_id
            """), {'template_id': template_id})
            
            row = result.fetchone()
            if row:
                return SchemaTemplate.from_db_row(dict(row._mapping))
            return None
    
    def create_template(
        self,
        template_id: str,
        template_name: str,
        version: str,
        classification_type: str,
        schema_definition: Dict,
        description: str = "",
        fields_description: Dict = None,
        created_by: str = ""
    ) -> SchemaTemplate:
        """
        Create a new schema template.
        
        Args:
            template_id: Unique identifier (e.g., 'visa_template_v2')
            template_name: Display name
            version: Version string (e.g., '2.0')
            classification_type: Type this template is for
            schema_definition: JSON schema defining fields
            description: Template description
            fields_description: Description for each field
            created_by: Who created the template
            
        Returns:
            Created SchemaTemplate
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            conn.execute(text("""
                INSERT INTO classification_schema_templates 
                (template_id, template_name, version, classification_type, 
                 schema_definition, description, fields_description, created_by, is_active)
                VALUES (:template_id, :template_name, :version, :classification_type,
                        :schema_definition, :description, :fields_description, :created_by, TRUE)
            """), {
                'template_id': template_id,
                'template_name': template_name,
                'version': version,
                'classification_type': classification_type,
                'schema_definition': json.dumps(schema_definition),
                'description': description,
                'fields_description': json.dumps(fields_description or {}),
                'created_by': created_by
            })
        
        return self.get_template(template_id)
    
    def update_template(
        self,
        template_id: str,
        template_name: str = None,
        schema_definition: Dict = None,
        description: str = None,
        fields_description: Dict = None,
        is_active: bool = None
    ) -> Optional[SchemaTemplate]:
        """
        Update an existing schema template.
        
        Note: Changing schema_definition may affect validation of existing data.
        
        Args:
            template_id: Template to update
            Other args: Fields to update (None = don't change)
            
        Returns:
            Updated SchemaTemplate or None if not found
        """
        from sqlalchemy import text
        
        # Build dynamic update query
        updates = []
        params = {'template_id': template_id}
        
        if template_name is not None:
            updates.append("template_name = :template_name")
            params['template_name'] = template_name
        if schema_definition is not None:
            updates.append("schema_definition = :schema_definition")
            params['schema_definition'] = json.dumps(schema_definition)
        if description is not None:
            updates.append("description = :description")
            params['description'] = description
        if fields_description is not None:
            updates.append("fields_description = :fields_description")
            params['fields_description'] = json.dumps(fields_description)
        if is_active is not None:
            updates.append("is_active = :is_active")
            params['is_active'] = is_active
        
        if not updates:
            return self.get_template(template_id)
        
        with self.db.get_connection() as conn:
            conn.execute(text(f"""
                UPDATE classification_schema_templates 
                SET {', '.join(updates)}
                WHERE template_id = :template_id
            """), params)
        
        return self.get_template(template_id)
    
    def delete_template(self, template_id: str) -> bool:
        """
        Delete a schema template.
        
        Templates with dependent data are deactivated instead of deleted.
        
        Args:
            template_id: Template to delete
            
        Returns:
            True if deleted/deactivated, False if not found
        """
        from sqlalchemy import text
        
        template = self.get_template(template_id)
        if not template:
            return False
        
        with self.db.get_connection() as conn:
            # Check for dependent data
            result = conn.execute(text("""
                SELECT COUNT(*) FROM classified_data 
                WHERE schema_template_id = :template_id
            """), {'template_id': template_id})
            count = result.fetchone()[0]
            
            if count > 0:
                # Deactivate if has data
                conn.execute(text("""
                    UPDATE classification_schema_templates 
                    SET is_active = FALSE 
                    WHERE template_id = :template_id
                """), {'template_id': template_id})
            else:
                # Safe to delete
                conn.execute(text("""
                    DELETE FROM classification_schema_templates 
                    WHERE template_id = :template_id
                """), {'template_id': template_id})
        
        return True
    
    def clone_template(
        self,
        source_template_id: str,
        new_template_id: str,
        new_version: str,
        new_name: str = None
    ) -> Optional[SchemaTemplate]:
        """
        Clone an existing template to create a new version.
        
        Args:
            source_template_id: Template to clone
            new_template_id: ID for the new template
            new_version: Version for the new template
            new_name: Name for the new template (uses source name + version if not provided)
            
        Returns:
            New SchemaTemplate or None if source not found
        """
        source = self.get_template(source_template_id)
        if not source:
            return None
        
        return self.create_template(
            template_id=new_template_id,
            template_name=new_name or f"{source.template_name} v{new_version}",
            version=new_version,
            classification_type=source.classification_type,
            schema_definition=source.schema_definition,
            description=f"Cloned from {source_template_id}. {source.description}",
            fields_description=source.fields_description
        )
    
    def validate_data(self, data: Dict, template_id: str) -> Tuple[bool, List[str]]:
        """
        Validate data against a schema template.
        
        Args:
            data: The data to validate
            template_id: Template to validate against
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        template = self.get_template(template_id)
        if not template:
            return False, [f"Template '{template_id}' not found"]
        
        return template.validate_data(data)
    
    def build_extraction_prompt(self, template_id: str, content: str, country: str = "") -> str:
        """
        Build an LLM extraction prompt based on the template schema.
        
        Args:
            template_id: Template to use
            content: Page content to extract from
            country: Country context
            
        Returns:
            Formatted prompt string
        """
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template '{template_id}' not found")
        
        # Build field descriptions
        fields_desc = []
        for field_name, field_def in template.schema_definition.items():
            if isinstance(field_def, dict):
                field_type = field_def.get('type', 'string')
                required = field_def.get('required', False)
                desc = field_def.get('description', '')
                req_str = " (REQUIRED)" if required else ""
                fields_desc.append(f"- {field_name}: {field_type}{req_str} - {desc}")
            else:
                fields_desc.append(f"- {field_name}: string")
        
        fields_text = "\n".join(fields_desc)
        
        prompt = f"""Extract {template.classification_type} information from the following content.

Country context: {country or 'Not specified'}

Content to analyze:
{content[:5000]}

Extract the following fields in JSON format:
{fields_text}

IMPORTANT:
1. Return ONLY valid JSON, no markdown or explanations
2. If a field is not found in the content, use null or empty value
3. Required fields must have values if the information is available
4. For arrays, return empty array [] if no items found
5. For objects, return empty object {{}} if no data found

Return the extracted data as a JSON object matching this structure:
{json.dumps(template.schema_definition, indent=2)}
"""
        return prompt
    
    def get_template_stats(self, template_id: str) -> Dict:
        """
        Get usage statistics for a template.
        
        Args:
            template_id: The template to get stats for
            
        Returns:
            Dict with stats
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            # Total items using this template
            result = conn.execute(text("""
                SELECT COUNT(*) FROM classified_data 
                WHERE schema_template_id = :template_id AND is_latest = TRUE
            """), {'template_id': template_id})
            total = result.fetchone()[0]
            
            # By validation status
            result = conn.execute(text("""
                SELECT validation_status, COUNT(*) as count 
                FROM classified_data 
                WHERE schema_template_id = :template_id AND is_latest = TRUE
                GROUP BY validation_status
            """), {'template_id': template_id})
            by_status = {row[0]: row[1] for row in result.fetchall()}
            
            # By country
            result = conn.execute(text("""
                SELECT country, COUNT(*) as count 
                FROM classified_data 
                WHERE schema_template_id = :template_id AND is_latest = TRUE
                GROUP BY country
                ORDER BY count DESC
                LIMIT 10
            """), {'template_id': template_id})
            by_country = {row[0]: row[1] for row in result.fetchall()}
            
            return {
                'total_items': total,
                'by_validation_status': by_status,
                'by_country': by_country
            }
    
    def get_default_templates(self) -> Dict[str, SchemaTemplate]:
        """
        Get the default template for each classification type.
        
        Returns:
            Dict mapping type_id -> SchemaTemplate
        """
        from sqlalchemy import text
        
        with self.db.get_connection() as conn:
            result = conn.execute(text("""
                SELECT ct.type_id, cst.*
                FROM classification_types ct
                LEFT JOIN classification_schema_templates cst 
                    ON ct.default_template_id = cst.template_id
                WHERE ct.is_active = TRUE AND cst.is_active = TRUE
            """))
            
            defaults = {}
            for row in result.fetchall():
                row_dict = dict(row._mapping)
                type_id = row_dict.get('type_id')
                if type_id and row_dict.get('template_id'):
                    defaults[type_id] = SchemaTemplate.from_db_row(row_dict)
            
            return defaults
