"""The calls of the comparison: every method with every model, and what must be refused. All texts are invented."""
import texts

TALK = [
    "The invoice for the solar panels is overdue.", "Your bill for the photovoltaic installation has not been paid.", "How do I reset my password?",
    "I forgot my password and cannot log in.", "The cat sleeps on the warm roof.", "A cat is lying on top of the house in the sun.",
    "De factuur voor de zonnepanelen is nog niet betaald.", "La réunion est reportée à jeudi matin.", "The meeting is moved to Thursday morning.",
    "Fresh tomatoes and basil make a good sauce.", "Boil the pasta for nine minutes.", "The server ran out of memory during the night.",
]
PEOPLE = [
    "Anna Smith works for Acme in Paris; mail anna@example.com or call +32 470 12 34 56.", "Le président de la société Orange, Marc Dubois, habite 12 rue des Lilas, 75011 Paris.",
    "My card is 4111 1111 1111 1111, IBAN BE68 5390 0754 7034, born on 12/03/1981.", "The United Nations met in Geneva with delegates of Toyota and FC Barcelona.",
    "user: jdoe42, ip 192.168.10.7, see https://example.com/u/jdoe42", "nothing here", "", "   ", "東京でトヨタの田中さんに会いました。", "Price: $1,250.50 or €900, at 14:30 on Monday.",
]


def r(_domain, _method, **request):
    return [_domain, _method, {"request": request}]


def web_calls():
    """The web addresses. Of a refusal Rust's words are compared when it says it in JSON."""
    key = "ab" * 32
    ask = lambda what, body=None, **headers: ["web", what, {"body": body, "headers": {k.replace("_", "-"): v for k, v in headers.items()}}]
    out = [ask("GET /v1/models"), ask("GET /health.json"), ask("GET /nothing"), ask("GET /v1/embeddings"), ask("POST /v1/models", {})]
    for model in ("", None, "bekko-a8m", "bge-small-q1", "bge-small-q2", "bge-base-q3", "bge-base-q4", "gte-multilingual-base", "text-embedding-3-small", "text-embedding-3-large", "bge-small", "bge-base"):
        for form in (None, "float", "base64"):
            out.append(ask("POST /v1/embeddings", {"model": model, "input": TALK, "encoding_format": form}))
        out.append(ask("POST /v1/embeddings", {"model": model, "input": texts.long(1500)}))
    e = "POST /v1/embeddings"
    for body in ({"input": TALK[0]}, {"input": TALK[0], "dimensions": 384}, {"input": TALK[0], "dimensions": 100}, {"input": "", "user": "me"}, {"input": ["", " "]}, {"input": []}, {"input": "a", "model": "gpt-4"}, {"input": "a", "model": 3},
                 {"input": "a", "encoding_format": "int8"}, {"input": [1, 2]}, {"input": None}, {}, [], "{", "", {"input": "a", "dimensions": -1}, {"input": ["x"] * 257}, {"input": "x" * 500_001}, {"input": "a", "dimensions": 384.5}):
        out.append(ask(e, body))
    out.append(ask(e, {"input": "a"}, content_type="text/plain"))
    for headers in ({"x_hero_peer": key}, {"x_hero_peer": key, "x_hero_admission": "open"}, {"x_hero_peer": "short"}, {"x_hero_person": "0123456789" * 4}, {"x_hero_person": "ann"}, {"x_hero_person": ""}, {"x_hero_user": "ann"}, {"x_hero_peer": key, "x_proxy_auth_method": "none"}, {"x_hero_flow": "f"}):
        out.append(ask(e, {"input": "a relayed call"}, **headers))
    k = "POST /v1/rerank"
    for query in (TALK[2], "What do I need for pasta?", "facture impayée"):
        for more in ({}, {"top_n": 3}, {"top_n": 0}, {"top_n": 99, "model": "another"}):
            out.append(ask(k, {"query": query, "documents": TALK, **more}))
        out.append(ask(k, {"query": query, "documents": [{"text": t, "title": "x"} for t in TALK[:5]]}))
        # Each passage alone: there Rust rounds nothing else with it, so the scores themselves are compared.
        out += [ask(k, {"query": query, "documents": [t]}) for t in TALK]
    for body in ({"query": "", "documents": ["a"]}, {"query": "q", "documents": []}, {"documents": ["a"]}, {"query": "q"}, {"query": "q", "documents": [{"x": 1}]}, {"query": "q", "documents": ["a"], "top_n": -1}, "x"):
        out.append(ask(k, body))
    return out


def all_calls():
    out = [["admin", m, {}] for m in ("health", "system_ping", "models_list")]
    short, many = texts.short(), texts.many(60)
    for q in (6, 2, 4, 1, 3, 5):
        out.append(r("embed", "embed", texts=short, quality=q))
        out.append(r("embed", "embed", texts=many, quality=q))
        out.append(r("embed", "embed", texts=[texts.long(n) for n in (20, 60, 120, 240, 480, 900)], quality=q))
        for f in ("", "int8", "int4", "int2", "bit"):
            out.append(r("embed", "embed_packed", texts=short[:10], quality=q, format=f))
        out.append(r("embed", "embed_packed", texts=short[:10], quality=q, format="int4", dimensions=128))
        for a, b in zip(TALK, TALK[1:]):
            out.append(r("similarity", "similarity", a=a, b=b, quality=q))
        out.append(r("similarity", "nearest", query=TALK[0], candidates=TALK[1:], quality=q))
        out.append(r("similarity", "nearest", query=TALK[2], candidates=TALK + TALK[:3], quality=q, top_k=4))
        out.append(r("similarity", "similarity_matrix", texts=TALK, quality=q))
        for t in (0.5, 0.99):
            out.append(r("similarity", "cache_match", query=TALK[2], cached=TALK[3:] + [TALK[3]], threshold=t, quality=q))
        for method in ("kmeans", "agglomerative", "dbscan", "other"):
            out.append(r("cluster", "cluster", texts=TALK + many[:20], method=method, quality=q))
        out.append(r("cluster", "cluster", texts=TALK, k=3, quality=q))
        out.append(r("cluster", "cluster", texts=TALK, method="agglomerative", threshold=0.25, quality=q))
        out.append(r("cluster", "cluster", texts=TALK, method="dbscan", eps=0.35, min_pts=1, quality=q))
        for t in (0.6, 0.8, 1.0):
            out.append(r("cluster", "deduplicate", texts=TALK + TALK[:3], threshold=t, quality=q))
        for text in (" ".join(TALK[:6]), texts.long(60), TALK[7], "the and of", "12 34"):
            for n, d in ((0, 0.0), (1, 0.5), (3, 0.3)):
                out.append(r("keywords", "keywords", text=text, top_k=8, ngram_max=n, diversity=d, quality=q))
        labels = [{"name": "money", "description": "invoices, bills and payments", "examples": ["The bill is not paid."]}, {"name": "computers", "description": "software and servers", "examples": []},
                  {"name": "food", "description": "cooking and eating", "examples": ["Bake the bread.", "I like soup."]}, {"name": "animals", "description": "pets and wild animals"}]
        for text in TALK:
            out.append(r("classify", "classify", text=text, labels=labels, multi_label=False, quality=q))
            out.append(r("classify", "classify", text=text, labels=labels, multi_label=True, min_score=0.6, quality=q))
            out.append(r("classify", "intent", text=text, capabilities=labels, quality=q))
        out.append(r("classify", "intent", text=TALK[0], capabilities=labels, min_score=0.1, min_margin=0.0, quality=q))
    # The models that are not embedders.
    out.append(r("embed", "embed_long", texts=short[:12] + [texts.long(n) for n in (60, 600, 1500)]))
    out.append(r("embed", "embed_long", texts=[texts.long(400), "a b c"], max_length=100))
    out.append(r("embed", "embed_long", texts=[texts.long(400), "a b c"], max_length=64, chunking="mean"))
    docs = [{"id": f"d{i}", "text": t} for i, t in enumerate(TALK + short)]
    for query in (TALK[2], "What do I need for pasta?", "facture impayée", ""):
        out.append(r("embed", "rerank", query=query, docs=docs, top_k=50))
        out.append(r("embed", "rerank", query=query, docs=docs))
    out.append(r("embed", "rerank", query=TALK[2], docs=[{"id": "long", "text": texts.long(900)}, {"id": "empty", "text": ""}]))
    out.append(r("embed", "rerank", query=texts.long(900), docs=[{"id": "a", "text": TALK[0]}, {"id": "b", "text": texts.long(1200)}]))
    for text in PEOPLE + [" ".join(PEOPLE), " ".join(PEOPLE * 6), texts.long(700)] + short:
        out.append(["entities", "extract_entities", {"text": text}])
    for text in short + many + TALK + PEOPLE + [texts.long(n) for n in (5, 40, 200)] + texts.random_text(300):
        out.append(["classify", "detect_language", {"text": text}])
    # Nothing to do, and what is refused.
    for q in (6, 0, 7, 9):
        out.append(r("embed", "embed", texts=[], quality=q))
        out.append(r("similarity", "nearest", query="a", candidates=[], quality=q))
    out += [
        r("embed", "embed_packed", texts=[]), r("embed", "embed_packed", texts=["a"], format="int3"), r("embed", "embed_packed", texts=["a"], dimensions=12), r("embed", "embed_packed", texts=["a"], dimensions=0),
        r("embed", "embed_packed", texts=["a"], dimensions=392), r("embed", "embed_long", texts=[]), r("embed", "rerank", query="a", docs=[]), r("embed", "rerank", query="a", docs=docs, top_k=0),
        r("embed", "embed", texts=["a"] * 257), r("embed", "embed", texts=["a" * 500001]), r("embed", "embed", texts=["é" * 400000]), r("embed", "embed_long", texts=["a"] * 257),
        r("embed", "rerank", query="a", docs=[{"id": str(i), "text": "b"} for i in range(257)]), r("embed", "rerank", query="a" * 500001, docs=docs), ["entities", "extract_entities", {"text": "b" * 500001}],
        r("similarity", "similarity_matrix", texts=[]), r("similarity", "cache_match", query="a", cached=[], threshold=0.1), r("classify", "classify", text="a", labels=[], multi_label=False),
        r("classify", "intent", text="a", capabilities=[]), r("cluster", "cluster", texts=[]), r("cluster", "cluster", texts=[], method="dbscan"), r("cluster", "cluster", texts=["one"]), r("cluster", "deduplicate", texts=[], threshold=0.5),
        r("keywords", "keywords", text="", top_k=0, ngram_max=0, diversity=0.0), r("similarity", "nearest", query="a", candidates=["b"], top_k=0),
    ]
    return out + web_calls()
