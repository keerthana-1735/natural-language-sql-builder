import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv
from database import Database
import pandas as pd

# Load environment variables
load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="Custom Data Analytics - Text-to-SQL",
    page_icon="📊",
    layout="wide"
)

# Initialize database
def init_database():
    db = Database()
    db.setup_database()
    return db

def configure_gemini():
    """Configure Gemini AI with API key"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        st.error("❌ Please set GOOGLE_API_KEY in .env file")
        st.info("Get your API key from: https://aistudio.google.com/")
        st.stop()
    
    genai.configure(api_key=api_key)
    
    model_names = [
        'models/gemini-2.0-flash-001',
        'models/gemini-2.5-flash',
        'models/gemini-pro-latest',
        'models/gemini-2.0-flash-lite-001'
    ]
    
    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content("Say hello in one word")
            if response.text:
                st.success(f"✅ Successfully using model: {model_name}")
                return model
        except Exception as e:
            continue
    
    st.error("❌ All model attempts failed. Please check your API key.")
    st.stop()

def generate_sql_query(natural_language_query, schema_info):
    """Generate SQL query using Gemini"""
    
    prompt = f"""
    You are an expert SQL query generator for data analytics. Convert the following business question into a SQL query.
    
    Database Schema:
    {schema_info}
    
    Business Question: {natural_language_query}
    
    Important Instructions:
    1. Generate ONLY the SQL query without any explanations
    2. Use proper SQL syntax for SQLite
    3. Return only the SELECT query
    4. Don't use any markdown formatting or code blocks
    5. If the question is not clear or cannot be converted to SQL, return "ERROR: Cannot generate SQL"
    6. Use table and column names exactly as shown in the schema
    
    SQL Query:
    """
    
    try:
        model = configure_gemini()
        response = model.generate_content(prompt)
        sql_query = response.text.strip()
        
        # Clean the response
        if sql_query.startswith("```sql"):
            sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
        elif sql_query.startswith("```"):
            sql_query = sql_query.replace("```", "").strip()
        
        return sql_query
    except Exception as e:
        return f"ERROR: {str(e)}"

def main():
    st.title("📊 Custom Data Analytics - Text-to-SQL")
    st.markdown("Upload your CSV files and ask questions in plain English!")
    
    # Initialize database
    db = init_database()
    
    # Sidebar - File Upload Section
    with st.sidebar:
        st.header("📁 Upload Your Data")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Choose CSV file", 
            type=['csv'],
            help="Upload your CSV file to analyze"
        )
        
        if uploaded_file is not None:
            # Get table name from user
            table_name = st.text_input(
                "Enter table name for this CSV:",
                value=uploaded_file.name.replace('.csv', '').replace(' ', '_'),
                help="This will be the table name in the database"
            )
            
            if st.button("📥 Create Table from CSV") and table_name:
                with st.spinner("Creating table..."):
                    result = db.create_table_from_csv(uploaded_file, table_name)
                    st.success(result)
                    st.rerun()
        
        st.markdown("---")
        st.header("📋 Database Info")
        
        if st.button("🔄 Show Database Schema"):
            try:
                schema = db.get_table_info()
                st.text_area("Current Database Schema", schema, height=400)
            except Exception as e:
                st.error(f"Error getting schema: {str(e)}")
        
        st.markdown("---")
        st.subheader("💡 Sample Questions")
        
        sample_questions = [
            "Show me all records from the first table",
            "What are the top 10 records?",
            "Show summary statistics",
            "Count records by category",
            "Show average values for numeric columns"
        ]
        
        for question in sample_questions:
            if st.button(f"{question}", key=question):
                st.session_state.user_query = question
        
        st.markdown("---")
        st.subheader("🔧 Quick Actions")
        
        # Show available tables
        tables = db.get_table_names()
        if tables:
            st.write("**Available Tables:**")
            for table in tables:
                if st.button(f"📊 View {table}", key=f"view_{table}"):
                    result = db.execute_query(f"SELECT * FROM {table} LIMIT 100")
                    if result["success"]:
                        df = pd.DataFrame(result["data"], columns=result["columns"])
                        st.session_state.current_result = df
                        st.session_state.current_query = f"SELECT * FROM {table} LIMIT 100"
                        st.rerun()
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("💬 Ask Questions About Your Data")
        
        if 'user_query' not in st.session_state:
            st.session_state.user_query = ""
        
        user_query = st.text_area(
            "Enter your question:",
            value=st.session_state.user_query,
            placeholder="e.g., Show me the top 10 highest values, or Count records by category",
            height=100,
            key="query_input"
        )
        
        if st.button("🚀 Generate Analytics", type="primary"):
            if user_query.strip():
                with st.spinner("🤔 Generating SQL and analyzing data..."):
                    try:
                        schema_info = db.get_table_info()
                        sql_query = generate_sql_query(user_query, schema_info)
                        
                        st.subheader("📄 Generated SQL Query")
                        st.code(sql_query, language="sql")
                        
                        if not sql_query.startswith("ERROR"):
                            result = db.execute_query(sql_query)
                            
                            if result["success"]:
                                st.success("✅ Query executed successfully!")
                                
                                if result["data"]:
                                    df = pd.DataFrame(result["data"], columns=result["columns"])
                                    st.subheader("📊 Results")
                                    st.dataframe(df, use_container_width=True)
                                    
                                    # Show statistics
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric("Rows Returned", len(df))
                                    with col2:
                                        st.metric("Columns", len(df.columns))
                                    with col3:
                                        if len(df) == 1 and len(df.columns) == 1:
                                            try:
                                                st.metric("Value", f"{df.iloc[0,0]:,}")
                                            except:
                                                st.metric("Value", df.iloc[0,0])
                                        else:
                                            st.metric("Data Type", "Table")
                                    
                                    st.session_state.current_result = df
                                    st.session_state.current_query = sql_query
                                    
                                    # Show download button for results
                                    csv = df.to_csv(index=False)
                                    st.download_button(
                                        label="📥 Download Results as CSV",
                                        data=csv,
                                        file_name="query_results.csv",
                                        mime="text/csv"
                                    )
                                else:
                                    st.info("ℹ️ No results found for the query.")
                            else:
                                st.error(f"❌ Query execution failed: {result['error']}")
                        else:
                            st.error(f"❌ {sql_query}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
            else:
                st.warning("⚠️ Please enter a question.")
    
    with col2:
        st.subheader("⚡ Quick Insights")
        
        if 'current_result' in st.session_state:
            st.dataframe(st.session_state.current_result.head(10), use_container_width=True)
            
            if 'current_query' in st.session_state:
                with st.expander("View SQL Query"):
                    st.code(st.session_state.current_query, language="sql")
        
        st.subheader("📈 Database Overview")
        
        tables = db.get_table_names()
        if tables:
            for table in tables:
                try:
                    count_result = db.execute_query(f"SELECT COUNT(*) FROM {table}")
                    if count_result["success"]:
                        st.metric(f"Rows in {table}", f"{count_result['data'][0][0]:,}")
                except:
                    pass
        else:
            st.info("📁 No tables yet. Upload CSV files to get started!")

if __name__ == "__main__":
    main()