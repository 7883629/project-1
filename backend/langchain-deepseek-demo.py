from langchain_deepseek import ChatDeepSeek
from langchain_core.prompts import ChatPromptTemplate
import config

llm = ChatDeepSeek(
    model="deepseek-chat",
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
)
template = ChatPromptTemplate.from_messages(
    [
        ("system", "只依据提供资料回答，资料不足明确说明"),
        ("human", "资料:\n{content}\n\n 问题：{question}"),
    ]
)
prompt_value = template.invoke(
    {
        "content": """## 具体规则（学习用模拟规则）
1. **首件确认**：每日开线或更换产品型号时，必须执行“首件三检”（操作员自检、班组长互检、IPQC 专检）。首件确认合格并签字后，产线方可批量生产。
2. **定时巡检**：IPQC 质检员需每 2 小时对产线各工位进行一次巡回检查，每次随机抽取 3 件在制品，核查螺丝锁付扭矩（标准值：1.2 N·m ± 10%）及接插件插接是否到位。
3. **异常停线机制**：巡检中若连续发现 2 件同类型不良品，IPQC 有权立即发出停线指令，要求产线暂停作业并排查设备或治具原因。
4. **记录归档**：所有巡检数据须实时录入车间电子看板，不良品须放入工位旁的红色隔离盒中，严禁混入正常流转托盘。""",
        "question": "产过程质检（IPQC）的定时巡检频率是多久一次？什么情况下可以直接发出停线指令？",
    }
)
print(prompt_value)
# ai_msg = llm.invoke(prompt_value)
# print(ai_msg.content)
