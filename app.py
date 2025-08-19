import os

from flask import Flask, jsonify, request
from opensearchpy import OpenSearch

OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST", "opensearch")
OPENSEARCH_PORT = int(os.getenv("OPENSEARCH_PORT", 9200))
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASS = os.getenv("OPENSEARCH_PASS", "admin")

client = OpenSearch(
    hosts=[{"host": OPENSEARCH_HOST, "port": OPENSEARCH_PORT}],
    http_auth=(OPENSEARCH_USER, OPENSEARCH_PASS),
    use_ssl=False,
    verify_certs=False,
)

INDEX = "documents"


def init_index():
    if not client.indices.exists(index=INDEX):
        client.indices.create(
            index=INDEX,
            body={
                "mappings": {
                    "properties": {
                        "title": {"type": "text"},
                        "content": {"type": "text"},
                        "content_type": {"type": "keyword"},
                    }
                }
            },
        )


def load_docs():
    docs = [
        {
            "title": "First Doc",
            "content": "This is the first document about Python.",
            "content_type": "article",
        },
        {
            "title": "Second Doc",
            "content": "Content about OpenSearch and full-text search.",
            "content_type": "tutorial",
        },
        {
            "title": "Third Doc",
            "content": "Some random stuff with Docker deployment.",
            "content_type": "article",
        },
        {
            "title": "Fourth Doc",
            "content": "Short text about AI and ML.",
            "content_type": "note",
        },
    ]
    for i, doc in enumerate(docs):
        client.index(index=INDEX, id=i + 1, body=doc, refresh=True)


def search_docs(keyword, content_type=None):
    query = {
        "bool": {
            "must": [
                {"multi_match": {"query": keyword, "fields": ["title", "content"]}}
            ]
        }
    }
    if content_type:
        query["bool"]["filter"] = {"term": {"content_type": content_type}}

    response = client.search(index=INDEX, body={"query": query})

    results = []
    for hit in response["hits"]["hits"]:
        source = hit["_source"]
        results.append({"title": source["title"], "snippet": source["content"][:50]})
    return results


app = Flask(__name__)


@app.route("/init", methods=["POST"])
def init():
    init_index()
    load_docs()
    return jsonify({"status": "ok"})


@app.route("/search", methods=["GET"])
def search():
    keyword = request.args.get("q")
    ctype = request.args.get("type")
    results = search_docs(keyword, ctype)
    return jsonify(results)


if __name__ == "__main__":
    init_index()
    load_docs()
    app.run(host="0.0.0.0", port=5000)
