import streamlit as st
import json
import re
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="TechStore AI Support", page_icon="🛒")

# --- 1. SECURITY: LOAD API KEY ---
# This looks for the key inside the .streamlit/secrets.toml file
try:
    api_key = st.secrets["GOOGLE_API_KEY"]
except FileNotFoundError:
    st.error("secrets.toml not found. Please create the .streamlit folder and secrets.toml file.")
    st.stop()
except KeyError:
    st.error("GOOGLE_API_KEY is missing in secrets.toml.")
    st.stop()

# --- 2. DATA MANAGEMENT: LOAD JSON ---
@st.cache_data # Caches data so it doesn't reload on every click
def load_data():
    try:
        with open('data.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("Error: 'data.json' file not found. Please create it in the same folder.")
        return None

data = load_data()

if not data:
    st.stop() # Stop app if data is missing

# --- 3. LOGIC: RETRIEVAL FUNCTION ---
def lookup_order(user_input):
    """
    Scans user input for an Order ID (e.g., ORD-101) using the JSON data.
    """
    # Regex to find pattern "ORD-XXX" (case insensitive)
    match = re.search(r"(ORD-\d{3})", user_input, re.IGNORECASE)
    
    if match:
        order_id = match.group(1).upper()
        orders_db = data.get("orders", {})
        
        if order_id in orders_db:
            details = orders_db[order_id]
            return f"SYSTEM DATA FOUND: Order {order_id} contains {details['items']}. Status: {details['status']}. Est Delivery: {details['delivery_date']}."
        else:
            return f"SYSTEM DATA CHECK: User asked about {order_id}, but it is NOT in the database."
    return "" 

# --- 4. UI SETUP ---
st.title("🤖 Smart Customer Support Agent")
st.subheader("Scenario 03: E-commerce Platform")
st.caption("Using RAG (Retrieval Augmented Generation) with Gemini Pro")

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- 5. MAIN CHAT LOOP ---
if prompt := st.chat_input("Ask about policies, products, or track an order (e.g., ORD-101)"):
    
    # Display User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # --- STEP A: Retrieve Dynamic Context (The "R" in RAG) ---
    order_context = lookup_order(prompt)
    
    # Format product list from JSON for the AI to read easily
    product_list_text = "\n".join([f"- {p['name']}: {p['price']} ({p['desc']})" for p in data['products']])

    # --- STEP B: Construct the Prompt ---
    full_context = f"""
    STORE GENERAL POLICY:
    {data['general_policy']}
    
    PRODUCT CATALOG:
    {product_list_text}
    
    REAL-TIME ORDER STATUS (Priority Information):
    {order_context}
    """

    template = """
    You are a helpful Customer Support AI for an electronics store.
    
    INSTRUCTIONS:
    1. Answer the user's question based ONLY on the Context provided below.
    2. If the context contains specific Order Status info, report it exactly to the user.
    3. If the user asks for a product recommendation, suggest one from the catalog.
    4. Keep answers concise and professional.

    CONTEXT:
    {context}

    USER QUESTION: {question}
    """
    
    # --- STEP C: Generate Response (The "G" in RAG) ---
    try:
        # Initialize Gemini Model
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=api_key)
        
        # Create Prompt Object
        prompt_template = PromptTemplate(template=template, input_variables=["context", "question"])
        formatted_prompt = prompt_template.format(context=full_context, question=prompt)
        
        # Call API
        response = llm.invoke(formatted_prompt)
        ai_reply = response.content

        # Display AI Message
        st.session_state.messages.append({"role": "assistant", "content": ai_reply})
        with st.chat_message("assistant"):
            st.markdown(ai_reply)
            
    except Exception as e:
        st.error(f"An error occurred: {e}")