from collections import defaultdict
from functools import lru_cache
import logging
from pathlib import Path
import re

from rank_bm25 import BM25Plus
from langchain_core.documents import Document
from langchain_core.runnables import RunnableParallel


EN_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
ZH_MODEL = "BAAI/bge-small-zh"
LOGGER = logging.getLogger(__name__)


def language(text):
    han = len(re.findall(r"[\u3400-\u9fff]", text))
    latin = len(re.findall(r"[a-z]", text, flags=re.IGNORECASE))
    if not han and not latin:
        return None
    return "zh" if han * 3 >= latin else "en"


def tokens(text):
    result = []
    for token in re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", text.lower()):
        if len(token) > 1 and "\u3400" <= token[0] <= "\u9fff":
            result.extend(token[index:index + 2] for index in range(len(token) - 1))
        else:
            result.append(token)
    return result


@lru_cache(maxsize=6)
def keyword_index(texts):
    documents = [tokens(text) for text in texts]
    if not any(documents):
        return None, []
    return BM25Plus(documents), [set(document) for document in documents]


@lru_cache(maxsize=2)
def semantic_model(model_name):
    try:
        from huggingface_hub import try_to_load_from_cache
        from sentence_transformers import SentenceTransformer

        metadata = try_to_load_from_cache(model_name, "modules.json")
        if not isinstance(metadata, str):
            raise OSError("Embedding model is not cached.")
        return SentenceTransformer(str(Path(metadata).parent), device="cpu", local_files_only=True)
    except (ImportError, OSError, RuntimeError, ValueError):
        LOGGER.warning("Local embedding model unavailable; using BM25: %s", model_name)
        return None


@lru_cache(maxsize=6)
def semantic_vectors(texts, model_name):
    model = semantic_model(model_name)
    if model is None:
        return None
    return model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)


def keyword_rank(question, texts, limit):
    query = tokens(question)
    model, terms = keyword_index(texts)
    if not query or model is None:
        return []
    scores = model.get_scores(query)
    query_terms = set(query)
    found = (index for index, words in enumerate(terms) if query_terms & words)
    return sorted(found, key=lambda index: (-scores[index], index))[:limit]


def semantic_rank(question, texts, doc_language, limit):
    model_name = ZH_MODEL if doc_language == "zh" else EN_MODEL
    vectors = semantic_vectors(texts, model_name)
    if vectors is None:
        return []
    model = semantic_model(model_name)
    prompt = f"为这个句子生成表示以用于检索相关文章：{question}" if doc_language == "zh" else question
    query = model.encode(prompt, normalize_embeddings=True, show_progress_bar=False)
    scores = vectors @ query
    return sorted(range(len(texts)), key=lambda index: (-scores[index], index))[:limit]


def fuse_rankings(*rankings, limit=6, weights=None):
    scores = defaultdict(float)
    for ranking, weight in zip(rankings, weights if weights is not None else (1.0,) * len(rankings), strict=True):
        for rank, index in enumerate(ranking, 1):
            scores[index] += weight / (60 + rank)
    return sorted(scores, key=lambda index: -scores[index])[:limit]


def position_indices(question, size):
    if not size:
        return set()
    width = min(size, max(3, min(8, (size + 7) // 8)))
    anchors = set()
    for pattern, start in (
        (r"开头|起初|一开始|开场|\b(?:beginning|opening)\b", 0),
        (r"中段|中间部分|视频中间|\b(?:middle|midpoint)\b", (size - width) // 2),
        (r"结尾|末尾|最后一部分|片尾|\b(?:end|ending|closing)\b", size - width),
    ):
        if re.search(pattern, question, flags=re.IGNORECASE):
            anchors.update(range(start, start + width))
    return anchors


def hybrid_search(segments, doc_language, limit):
    documents = [
        Document(page_content=row["text"], metadata={"position": i, **{
            key: row[key] for key in ("id", "record_id", "speaker", "start_seconds", "end_seconds")
            if key in row
        }})
        for i, row in enumerate(segments)
    ]
    texts = tuple(doc.page_content for doc in documents)

    def lexical(query):
        return [documents[i] for i in keyword_rank(query, texts, limit)]

    def semantic(query):
        return [documents[i] for i in semantic_rank(query, texts, doc_language, limit)]

    def merge(results):
        # Positions are local to this meeting or time window, even for repeated text.
        keywords = [doc.metadata["position"] for doc in results["keywords"]]
        vectors = [doc.metadata["position"] for doc in results["vectors"]]
        return fuse_rankings(keywords, vectors, limit=limit), set(keywords[:3]) & set(vectors[:3])

    return RunnableParallel(keywords=lexical, vectors=semantic) | merge


def retrieve_segments(question, segments, doc_language, limit=6):
    if not segments:
        return []
    indices, _ = hybrid_search(segments, doc_language, limit * 2).invoke(question)
    return [segments[index] for index in indices[:limit]]


LONG_MEETING_SEGMENTS = 40
_FACET_BREAK = re.compile(
    r"[,，;；]|\band\s+(?=(?:did|does|do|was|were|is|what|which|when|why|how|who|whether)\b)"
    r"|以及(?:是否)?|另外|同时(?=还|是否)|并且", re.IGNORECASE)
_CONTEXT_DEPENDENCY = re.compile(
    r"^(?:(?:and|but|so)\s+)?(?:it|its|they|this|that|these|those|also|from|plus or minus)\b"
    r"|^(?:它|这个|那个|这些|那些|其|因此|也|上下浮动|±)|^\d+(?:\.\d+)?\s*%", re.IGNORECASE)
_FACT_QUESTION = re.compile(
    r"^\s*(?:who|when|how (?:much|many)|what (?:date|amount|price|number))\b"
    r"|(?:多少钱|多少人|哪一天|哪一年|什么时候|谁负责)", re.IGNORECASE)
_SYNTHESIS_QUESTION = re.compile(
    r"\b(?:compare|summari[sz]e|explain|why|how did|across|changes?|reasons?)\b"
    r"|总结|归纳|对比|为什么|变化|原因|分别", re.IGNORECASE)
_COMPOUND_QUESTION = re.compile(r"\band\b|以及|并且|分别|同时|[、，,；;]", re.IGNORECASE)


def question_facets(question):
    clauses = [clause.strip(" ?？") for clause in _FACET_BREAK.split(question)]
    return [clause for clause in clauses if len(tokens(clause)) >= 3][:3]


def layered_rank(query, segments, doc_language, *, wider=False, rerank=False, trace=None, probe=True):
    limit = 16 if wider else 10
    search = hybrid_search(segments, doc_language, 2 * limit)
    direct, agreed = search.invoke(query)
    facets = question_facets(query)
    synthesis = len(facets) > 1 or _SYNTHESIS_QUESTION.search(query)
    atomic = not synthesis and _FACT_QUESTION.search(query) and not _COMPOUND_QUESTION.search(query)
    fast = probe and not wider and atomic and bool(direct) and direct[0] in agreed
    if trace is not None:
        trace.update(query_shape="atomic" if atomic else "synthesis" if synthesis else "focused",
                     retrieval_pass="atomic_probe" if fast else "layered", rerank_applied=False)
    if fast:
        return direct[:5]
    pooled = direct
    if len(facets) > 1:
        local = []
        for facet in facets:
            matches, _ = search.invoke(facet)
            local.extend(matches[:(4 if wider else 2)])
        pooled = list(dict.fromkeys([*local, *pooled]))
    if rerank and len(pooled) > limit:
        terms = set(tokens(query))
        base = {i: rank for rank, i in enumerate(pooled)}
        pooled.sort(key=lambda i: -(1 / (12 + base[i]) + .013 * len(terms.intersection(tokens(segments[i]["text"])))))
        if trace is not None:
            trace["rerank_applied"] = True
    return pooled[:limit]


def nearby_segments(segments, index):
    """Stay within the same source and exclude long gaps when expanding evidence."""
    here = segments[index]
    for other in (index - 1, index + 1):
        if not 0 <= other < len(segments):
            continue
        before, after = sorted((index, other))
        left, right = segments[before], segments[after]
        end, start = left.get("end_seconds"), right.get("start_seconds")
        if here["id"].split("segment-", 1)[0] != segments[other]["id"].split("segment-", 1)[0]:
            continue
        if end is not None and start is not None and start - end > 15:
            continue
        yield other


def expand_context(segments, ranked, *, wider=False):
    selected = set(ranked)
    for index in ranked:
        for other in nearby_segments(segments, index):
            selected.add(other)
            if wider or _CONTEXT_DEPENDENCY.search(segments[other]["text"]):
                selected.update(nearby_segments(segments, other))
    return sorted(selected)


def complete_reference_ids(segments, identifiers):
    selected = set(identifiers[:6])
    positions = {item["id"]: i for i, item in enumerate(segments)}
    for identifier in identifiers[:6]:
        index = positions.get(identifier)
        if index is not None and _CONTEXT_DEPENDENCY.search(segments[index]["text"]):
            for i in nearby_segments(segments, index):
                if i < index and len(selected) < 6:
                    selected.add(segments[i]["id"])
    return [item["id"] for item in segments if item["id"] in selected]
