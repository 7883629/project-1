def build_where(process: str | None = None,
                doc_type: str | None = None,
                version: str | None = None) -> dict | None:
    where = None
    conditions = []

    if process is not None and (len(process.strip()) == 0):
        raise ValueError("Process must not be empty")

    if doc_type is not None and (len(doc_type.strip()) == 0):
        raise ValueError("doc_type must not be empty")

    if version is not None and (len(version.strip()) == 0):
        raise ValueError("Process must not be empty")

    if process is not None:
        process = process.strip()
        conditions.append({"process": {"$contains": process}})
    if doc_type is not None:
        doc_type = doc_type.strip()
        conditions.append({"doc_type": {"$eq": doc_type}})

    if version is not None:
        version = version.strip()
        conditions.append({"version": {"$eq": version}})

    if len(conditions) >= 2:
        where = {"$and": conditions}

    if len(conditions) == 1:
        where = conditions[0]
    return where