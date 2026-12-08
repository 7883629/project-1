  q1 = "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？"
    print("=== 纯向量 top3 ===")
    for item in vector_search(q1, top_k=3, process="来料", version="V1.2"):
        print(item)
    print("=== BM25 top3 ===")
    for item in bm25_search(q1, top_k=3, process="来料", version="V1.2"):
        print(item)
    print("=== 混合 RRF top3 ===")
    for item in hybrid_search(q1, top_k=3, process="来料", version="V1.2"):
        print(item)
  

if __name__ == "__main__":
    q1 = "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？"
    print("=== 纯向量 top3 ===")
    for item in vector_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)
    print("=== BM25 top3 ===")
    for item in bm25_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)
    print("=== 混合 RRF top3 ===")
    for item in hybrid_search(q1, top_k=3, process="来料", version="V2.0"):
        print(item)

=== 纯向量 top3 ===
('缺陷处理.md_1', 0.5555104613304138)
('缺陷处理.md_0', 0.612454354763031)
=== BM25 top3 ===
('缺陷处理.md_0', -1.3625015895511707)
('缺陷处理.md_1', -1.4640231315322647)
=== 混合 RRF top3 ===
('缺陷处理.md_1', 0.03252247488101534)
('缺陷处理.md_0', 0.03252247488101534)