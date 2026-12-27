
from app.rag.retriever import retrieve_medical_knowledge

question = "What is a blood glucose test?"

print("\nQUESTION:", question)

results = retrieve_medical_knowledge(
    question,
    top_k=3
)

print("\nRETRIEVED RESULTS:")

for index, item in enumerate(results, 1):
    print(f"\nResult {index}")
    print("Title:", item.get("title"))
    print("Source:", item.get("source"))
    print("URL:", item.get("source_url"))
    print("Distance:", item.get("distance"))

print("\nRETRIEVAL TEST COMPLETED")
