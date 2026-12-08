# 发制品工艺知识库问答（项目 1）
根据SOP文档回答用户问题，数据全部是自建的

## 功能
- 带引用的问答：答案里标注 [chunk_id]，sources 返回来源和 distance
- 按工序 / 文档类型 / 版本过滤
- 评估：30 题评估集 + 自建打分脚本

## 目录结构
（backend/api 接口、backend/docs 测试文档、backend/eval 测试代码）

## 环境准备
uv sync
cp .env.example .env   # 填入自己的密钥

## 入库
见doc_init文件 

## 启动与调用
（你平时启动服务的命令）
curl -X 'POST' \
  'http://127.0.0.1:8000/rag/ask' \
  -H 'accept: */*' \
  -H 'Content-Type: application/json' \
  -d '{
  "question": "string",
  "process": "string",
  "doc_type": "string",
  "version": "string"
}'

{
  "answer": "string",
  "sources": [
    {
      "chunk_id": "string",
      "source": "string",
      "content": "string",
      "distance": 0
    }
  ]
}

## 评估
（pycharm中运行 check_eval_set.py、run_eval.py 的命令，链接到 eval/eval-report.md）

## 已知局限
1、每次运行结果会波动
2、关键词判拒答会误判
3、表格行会被切块切断
