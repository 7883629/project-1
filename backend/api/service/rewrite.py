MANUAL_REWRITES = {
    "某批来料共有 30 箱，最少开箱抽检多少箱？关键尺寸公差是多少？": [
        "来料批量为 30 箱时，最少需要开箱抽检多少箱？",
        "来料检验中关键尺寸的公差标准是多少？",
    ],
    "某批来料在入库抽检时发现关键尺寸超差，评审前应贴什么颜色、什么状态的标签？质量工程师最迟需在多长时间内组织评审会？": [
        "入库抽检发现关键尺寸超差，评审前应贴什么颜色的标签？",
        "入库抽检发现关键尺寸超差，评审前标签的状态应标注为什么？",
        "入库抽检发现关键尺寸超差后，质量工程师最迟需在多长时间内组织评审会？",
    ],
    "来料尺寸不对，贴黄的那个是啥意思": [
        "来料检验中尺寸不合格（超差）时应贴什么标签？",
        "来料检验中贴黄色标签代表什么状态或含义？",
    ],
}


def rewrite_query(question: str) -> list[str]:
    try:
        if question is None:
            return []
        question = question.strip()

        manual = MANUAL_REWRITES.get(question)

        if manual is not None and len(manual) > 0:
            return manual
        return [question]
    except Exception as e:
        print(e)
        return [question]


def main():
    rewrite_query("某批来料共有 30 箱，最少开箱抽检多少箱？关键尺寸公差是多少？")

if __name__ == "__main__":
    main()
