import json
from anthropic import Anthropic

client = Anthropic()
with open("data/batch_id.txt") as f:
    batch_id = f.read().strip()

batch = client.messages.batches.retrieve(batch_id)
print(f"Status: {batch.processing_status}")

if batch.processing_status == "ended":
    results = []
    for entry in client.messages.batches.results(batch_id):
        results.append({
            "cluster_id": entry.custom_id,
            "result": entry.result.message.content[0].text
        })
    with open("data/stage3_albums.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved {len(results)} album results")
