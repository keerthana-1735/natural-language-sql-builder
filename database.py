import sqlite3
import pandas as pd
from sqlalchemy import create_engine, text
import streamlit as st

class Database:
    def __init__(self, db_name="business.db"):
        self.db_name = db_name
        self.engine = create_engine(f"sqlite:///{db_name}")
    
    def setup_database(self):
        """Create database with your uploaded CSV files"""
        conn = sqlite3.connect(self.db_name)
        conn.close()
        return "Database ready for your CSV files!"
    
    def create_table_from_csv(self, csv_file, table_name):
        """Create a table from uploaded CSV file"""
        try:
            # Read CSV file
            df = pd.read_csv(csv_file)
            
            # Create table in SQLite
            conn = sqlite3.connect(self.db_name)
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            conn.close()
            
            return f"✅ Table '{table_name}' created successfully with {len(df)} rows!"
        except Exception as e:
            return f"❌ Error creating table: {str(e)}"
    
    def get_table_info(self):
        """Get database schema information"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        schema_info = []
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        if not tables:
            return "No tables found. Please upload CSV files first."
        
        for table in tables:
            table_name = table[0]
            schema_info.append(f"Table: {table_name}")
            
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            for col in columns:
                col_id, col_name, col_type, not_null, default_val, pk = col
                schema_info.append(f"  - {col_name} ({col_type})")
            
            # Show sample data
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
            sample_data = cursor.fetchall()
            if sample_data:
                schema_info.append("  Sample data:")
                columns = [description[0] for description in cursor.description]
                for row in sample_data:
                    schema_info.append(f"    {dict(zip(columns, row))}")
            
            schema_info.append("")  # Empty line between tables
        
        conn.close()
        return "\n".join(schema_info)
    
    def execute_query(self, query):
        """Execute SQL query and return results"""
        try:
            with self.engine.connect() as conn:
                clean_query = query.strip().rstrip(';')
                result = conn.execute(text(clean_query))
                columns = result.keys()
                data = result.fetchall()
                
                return {
                    "success": True,
                    "columns": list(columns),
                    "data": data,
                    "rowcount": len(data)
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_table_names(self):
        """Get list of all table names"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [table[0] for table in cursor.fetchall()]
        conn.close()
        return tables