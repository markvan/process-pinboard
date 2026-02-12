

import os
from langchain_nvidia_ai_endpoints import NVIDIAEmbeddings, ChatNVIDIA
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv

# 1. SETUP
os.environ["NVIDIA_API_KEY"] = os.getenv("NVIDIA_API_KEY")

# 2. INGESTION
loader = PyPDFLoader("/Users/mark/Downloads/gemini-for-google-workspace-prompting-guide-101.pdf")
docs = loader.load()
splits = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200).split_documents(docs)
print(f"Loaded {len(splits)} chunks.")

# 3. STORAGE & RETRIEVER
embeddings = NVIDIAEmbeddings(model="nvidia/nv-embed-v1")
vectorstore = Chroma.from_documents(documents=splits, embedding=embeddings)
retriever = vectorstore.as_retriever()
print("Vectorstore loaded.")

# 4. THE LCEL RAG PIPELINE
model = ChatNVIDIA(model="meta/llama-3.3-70b-instruct")
parser = StrOutputParser()
print("LLM loaded.")

prompt = ChatPromptTemplate.from_template("""
Answer the question based ONLY on the provided context:
{context}

Question: {question}
""")

# Helper to join retrieved document chunks into one string
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

# The "Manual" Chain:
# 1. Fetch context via retriever | 2. Pass question through | 3. Format prompt | 4. Run LLM | 5. Parse to string
rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | model
    | parser
)

# 5. EXECUTE
print(rag_chain.invoke("What are the elements of a great prompt?"))