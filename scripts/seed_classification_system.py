"""
Seed Classification System - Create default types and templates

Run this script after database initialization to set up the flexible classification system.

Usage:
    python scripts/seed_classification_system.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import Database
from sqlalchemy import text
import json


def seed_classification_types(db: Database) -> int:
    """Seed default classification types."""

    types = [
        {
            'type_id': 'visa',
            'type_name': 'Visa Program',
            'default_template_id': 'visa_standard_v2',
            'description': 'Immigration visa programs with requirements, fees, and eligibility criteria',
            'icon': '🛂',
            'color': '#2196F3',
            'is_active': True,
            'is_system': True,
            'metadata': json.dumps({'category': 'immigration', 'priority': 1})
        },
        {
            'type_id': 'general_content',
            'type_name': 'General Content',
            'default_template_id': 'general_content_standard_v2',
            'description': 'General immigration information, guides, FAQs, and processes',
            'icon': '📄',
            'color': '#4CAF50',
            'is_active': True,
            'is_system': True,
            'metadata': json.dumps({'category': 'information', 'priority': 2})
        }
    ]

    count = 0
    with db.get_connection() as conn:
        for t in types:
            # Check if exists
            result = conn.execute(text(
                "SELECT id FROM classification_types WHERE type_id = :type_id"
            ), {'type_id': t['type_id']})

            if result.fetchone():
                print(f"  - Type '{t['type_id']}' already exists, skipping")
                continue

            conn.execute(text("""
                INSERT INTO classification_types
                (type_id, type_name, default_template_id, description, icon, color, is_active, is_system, metadata)
                VALUES (:type_id, :type_name, :default_template_id, :description, :icon, :color, :is_active, :is_system, :metadata)
            """), t)
            conn.commit()
            count += 1
            print(f"  - Created type: {t['type_id']}")

    return count


def seed_schema_templates(db: Database) -> int:
    """Seed default schema templates."""

    # Visa schema - comprehensive extraction
    visa_schema = {
        'visa_type': {
            'type': 'string',
            'required': True,
            'description': 'Official name of the visa program'
        },
        'country': {
            'type': 'string',
            'required': True,
            'description': 'Country code (e.g., AU, CA, UK)'
        },
        'category': {
            'type': 'string',
            'required': False,
            'description': 'Visa category',
            'enum': ['work', 'study', 'family', 'tourist', 'business', 'residence', 'skilled']
        },
        'requirements': {
            'type': 'object',
            'required': False,
            'description': 'Eligibility requirements (age, education, experience, language, etc.)'
        },
        'fees': {
            'type': 'object',
            'required': False,
            'description': 'Fee structure (application fee, biometrics, etc.)'
        },
        'processing_time': {
            'type': 'string',
            'required': False,
            'description': 'Typical processing time'
        },
        'documents_required': {
            'type': 'array',
            'required': False,
            'description': 'List of required documents'
        },
        'source_urls': {
            'type': 'array',
            'required': False,
            'description': 'Source URLs for this information'
        }
    }

    # General content schema
    general_content_schema = {
        'title': {
            'type': 'string',
            'required': True,
            'description': 'Content title'
        },
        'country': {
            'type': 'string',
            'required': True,
            'description': 'Country code'
        },
        'content_type': {
            'type': 'string',
            'required': True,
            'description': 'Type of content',
            'enum': ['guide', 'faq', 'process', 'requirements', 'timeline', 'overview', 'employment', 'healthcare', 'benefits', 'education']
        },
        'summary': {
            'type': 'string',
            'required': False,
            'description': 'Brief summary of the content'
        },
        'key_points': {
            'type': 'array',
            'required': False,
            'description': 'Key takeaways as bullet points'
        },
        'content': {
            'type': 'string',
            'required': False,
            'description': 'Full content text'
        },
        'application_links': {
            'type': 'array',
            'required': False,
            'description': 'Related application links'
        },
        'source_url': {
            'type': 'string',
            'required': False,
            'description': 'Source URL'
        }
    }

    templates = [
        {
            'template_id': 'visa_standard_v2',
            'template_name': 'Visa Program (Standard)',
            'version': '2.0',
            'classification_type': 'visa',
            'schema_definition': json.dumps(visa_schema),
            'description': 'Standard visa extraction schema with all common fields',
            'fields_description': json.dumps({
                'visa_type': 'The official name of the visa (e.g., "Skilled Worker Visa Subclass 482")',
                'requirements': 'Include age limits, education, work experience, language requirements',
                'fees': 'Include all fees: application, biometrics, health checks, etc.'
            }),
            'is_active': True,
            'created_by': 'system'
        },
        {
            'template_id': 'general_content_standard_v2',
            'template_name': 'General Content (Standard)',
            'version': '2.0',
            'classification_type': 'general_content',
            'schema_definition': json.dumps(general_content_schema),
            'description': 'Standard general content extraction for guides, FAQs, and processes',
            'fields_description': json.dumps({
                'content_type': 'Categorize as: guide, faq, process, requirements, timeline, overview',
                'key_points': 'Extract 3-7 key takeaways as bullet points',
                'summary': 'Brief 1-2 sentence summary'
            }),
            'is_active': True,
            'created_by': 'system'
        }
    ]

    count = 0
    with db.get_connection() as conn:
        for t in templates:
            # Check if exists
            result = conn.execute(text(
                "SELECT id FROM classification_schema_templates WHERE template_id = :template_id"
            ), {'template_id': t['template_id']})

            if result.fetchone():
                print(f"  - Template '{t['template_id']}' already exists, skipping")
                continue

            conn.execute(text("""
                INSERT INTO classification_schema_templates
                (template_id, template_name, version, classification_type, schema_definition,
                 description, fields_description, is_active, created_by)
                VALUES (:template_id, :template_name, :version, :classification_type, :schema_definition,
                        :description, :fields_description, :is_active, :created_by)
            """), t)
            conn.commit()
            count += 1
            print(f"  - Created template: {t['template_id']}")

    return count


def verify_tables(db: Database) -> bool:
    """Verify that required tables exist."""
    required_tables = [
        'classification_types',
        'classification_schema_templates',
        'classified_data',
        'classification_buckets'
    ]

    with db.get_connection() as conn:
        for table in required_tables:
            result = conn.execute(text(f"SHOW TABLES LIKE '{table}'"))
            if not result.fetchone():
                print(f"  ERROR: Table '{table}' does not exist!")
                print(f"  Run the application first to create tables, or check database.py init_database()")
                return False
            print(f"  - Table '{table}' exists")

    return True


def main():
    print("=" * 60)
    print("SEED CLASSIFICATION SYSTEM")
    print("=" * 60)

    db = Database()

    # Step 1: Verify tables exist
    print("\n1. Verifying required tables...")
    if not verify_tables(db):
        print("\nAborting: Required tables are missing.")
        print("Run the application or execute init_database() first.")
        sys.exit(1)

    # Step 2: Seed classification types
    print("\n2. Seeding classification types...")
    types_created = seed_classification_types(db)

    # Step 3: Seed schema templates
    print("\n3. Seeding schema templates...")
    templates_created = seed_schema_templates(db)

    # Summary
    print("\n" + "=" * 60)
    print("SEED COMPLETE")
    print("=" * 60)
    print(f"  Classification types created: {types_created}")
    print(f"  Schema templates created: {templates_created}")

    # Verify counts
    with db.get_connection() as conn:
        result = conn.execute(text("SELECT COUNT(*) as cnt FROM classification_types"))
        total_types = result.fetchone()[0]

        result = conn.execute(text("SELECT COUNT(*) as cnt FROM classification_schema_templates"))
        total_templates = result.fetchone()[0]

    print(f"\nTotal in database:")
    print(f"  - Classification types: {total_types}")
    print(f"  - Schema templates: {total_templates}")
    print("\nFlexible classification system is ready!")


if __name__ == "__main__":
    main()
