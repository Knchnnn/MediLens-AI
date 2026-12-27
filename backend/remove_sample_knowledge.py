
from app.rag.vector_store import collection

# Find only records belonging to the temporary test document.
records = collection.get(
    where={"source": "sample_medical_knowledge.txt"}
)

ids = records.get("ids", [])

if ids:
    collection.delete(ids=ids)
    print(f"Removed {len(ids)} temporary chunks.")
else:
    print("No temporary sample chunks found.")

print("Remaining knowledge chunks:", collection.count())

