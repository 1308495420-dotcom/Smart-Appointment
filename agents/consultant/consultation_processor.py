"""
咨询流程处理器

负责协调整个咨询流程
"""

from typing import AsyncGenerator, Dict, Any
from .knowledge_retriever import KnowledgeRetriever
from .consultation_classifier import ConsultationClassifier
from .response_generator import ResponseGenerator


class ConsultationProcessor:
    """咨询流程处理器"""
    
    def __init__(self, knowledge_retriever: KnowledgeRetriever, 
                 consultation_classifier: ConsultationClassifier,
                 response_generator: ResponseGenerator):
        self.knowledge_retriever = knowledge_retriever
        self.consultation_classifier = consultation_classifier
        self.response_generator = response_generator
    
    async def process_consultation(self, user_input: str) -> str:
        """处理标准咨询"""
        # 1. 检索知识
        knowledge_docs = await self.knowledge_retriever.search_knowledge(user_input, top_k=3)
        
        # 2. 生成响应
        response = await self.response_generator.generate_response(user_input, knowledge_docs)
        
        return response
    
    async def process_consultation_stream(self, user_input: str, session_id: str) -> AsyncGenerator[str, None]:
        """处理流式咨询"""
        try:
            # 1. 检索知识
            knowledge_docs = await self.knowledge_retriever.search_knowledge(user_input, top_k=3)

            # 2. 注入实时技师数据，让 LLM 能回答"多少个技师"等动态问题
            dynamic_context = await self._get_dynamic_context()
            knowledge_docs.extend(dynamic_context)

            # 3. 生成响应
            async for token in self.response_generator.generate_response_stream(user_input, knowledge_docs):
                yield token

            # 4. 记录用户行为
            await self._record_consultation_behavior(user_input, knowledge_docs, session_id)

        except Exception as e:
            yield f"[REPLY][咨询机器人]抱歉，处理您的问题时出现了错误：{str(e)}"
    
    async def handle_unrelated_request(self, user_input: str, unrelated_callback, shared_state) -> AsyncGenerator[str, None]:
        """处理与咨询无关的请求"""
        # 重置状态
        if shared_state:
            from config.constants import StateEnum
            shared_state.value = StateEnum.CLASSIFY
        
        yield self.response_generator.create_unrelated_message()
        
        # 转给回调处理
        if unrelated_callback:
            async for token in unrelated_callback(user_input):
                yield token
    
    async def _get_dynamic_context(self) -> list:
        """注入实时业务数据（技师数量、排班等），让咨询回答更精准"""
        docs = []
        try:
            from services.technician_service import TechnicianService
            tech_service = TechnicianService()
            technicians = tech_service.get_all_technicians()

            if technicians:
                count = len(technicians)
                male_count = sum(1 for t in technicians if t.get('gender') == '男')
                female_count = count - male_count
                name_list = '、'.join(t['name'] for t in technicians)

                docs.append({
                    'content': (
                        f"当前共有 {count} 位技师（{male_count} 位男技师、{female_count} 位女技师）。"
                        f"技师名单：{name_list}。"
                    ),
                    'category': '技师信息（实时）',
                    'score': 1.0,
                })
        except Exception:
            pass
        return docs

    async def _record_consultation_behavior(self, user_input: str, knowledge_docs: list, session_id: str):
        """记录咨询行为"""
        try:
            from agents.user_behavior_agent import UserBehaviorAgent
            behavior_agent = UserBehaviorAgent()
            
            action_data = {
                'question': user_input,
                'knowledge_docs_used': len(knowledge_docs),
                'categories': list(set(doc.get('category', 'unknown') for doc in knowledge_docs)) if knowledge_docs else []
            }
            
            behavior_agent.record_behavior(
                action_type='consultation',
                action_data=action_data,
                session_id=session_id
            )
            
        except Exception as behavior_error:
            print(f"记录咨询行为失败：{behavior_error}")
