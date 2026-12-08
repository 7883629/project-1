from chromadb_demo import query_embeddings
from api.service.rewrite import rewrite_query
from api.service.rag import get_question_embedding

QUESTIONS = [
    {"id": "题1", "question": "某批来料共有 30 箱，最少开箱抽检多少箱？关键尺寸公差是多少？", "doc_type": None,
     "version": None, "process": None},
    {"id": "题4",
     "question": "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？",
     "doc_type": None, "version": None, "process": None},
    {"id": "口语", "question": "来料尺寸不对，贴黄的那个是啥意思", "doc_type": None, "version": None, "process": None},
]


# def query_ori():
#     for q in QUESTIONS:
#         question = q["question"]
#         question_embedding = get_question_embedding(question)
#         results = query_embeddings(question_embedding, q["doc_type"], q["version"], q["process"])
#         print("question:", question)
#         for r in results:
#             print("distance:", round(r.distance, 3), "chunk_id", r.chunk_id)


def query_rewrite():
    for q in QUESTIONS:
        question = q["question"]

        question_embedding = get_question_embedding(question)
        results = query_embeddings(question_embedding, q["doc_type"], q["version"], q["process"])
        print("question:", question)
        for r in results:
            print("distance:", round(r.distance, 3), "chunk_id", r.chunk_id)

        q_list = rewrite_query(question)
        merged = {}

        for q2 in q_list:
            question_embedding = get_question_embedding(q2)
            results = query_embeddings(question_embedding)
            for r in results:

                if merged.get(r.chunk_id) is None:
                    merged[r.chunk_id] = round(r.distance, 3)
                else:
                    merged[r.chunk_id] = round(min(r.distance, merged[r.chunk_id]),3)
        print("question:", q["id"],sorted(merged.items(),key=lambda x:x[1])[:3])


def main():
    query_rewrite()


if __name__ == "__main__":
    main()
