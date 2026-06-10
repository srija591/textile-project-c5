from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
import docx2txt

# Load DOCX
text = docx2txt.process("Indian_Textile_Knowledge_Base.docx")

# Split into sections by textile names
textiles = ["Bandhani", "Ikat", "Kalamkari", "Leheriya", "Madhubani", "Patola", "Pichwai"]

docs = []
current_textile = None
buffer = ""

lines = text.split("\n")

for line in lines:
    line = line.strip()

    if line in textiles:
        if buffer:
            docs.append(Document(page_content=buffer))
        current_textile = line
        buffer = line + "\n"
    else:
        buffer += line + "\n"

# last
if buffer:
    docs.append(Document(page_content=buffer))

# embeddings
embedding = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# create db
db = Chroma.from_documents(docs, embedding, persist_directory="rag_db")
db.persist()

print("✅ RAG created successfully")