from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List

from core.llm import LLMClient
from core.memory import ConversationMemory
from core.rag import SimpleRAG
from core.tools import BusinessTools


@dataclass
class WorkflowResult:
    answer: str
    intent: str
    action: str | None
    action_result: Dict[str, Any] | None
    sources: List[dict]
    used_llm: bool


class AssistantWorkflow:
    """A simple agent-style workflow: validate -> retrieve -> route -> act -> respond."""

    def __init__(self, rag: SimpleRAG, tools: BusinessTools, memory: ConversationMemory, llm: LLMClient) -> None:
        self.rag = rag
        self.tools = tools
        self.memory = memory
        self.llm = llm

    def classify_intent(self, question: str) -> str:
        q = question.lower()
        if any(word in q for word in ["create ticket", "raise ticket", "open ticket", "log ticket", "complaint"]):
            return "create_ticket"
        if any(word in q for word in ["employee", "emp code", "emp_code", "staff", "who is"]):
            return "employee_lookup"
        if any(word in q for word in ["report", "summary", "snapshot", "dashboard"]):
            return "generate_report"
        if re.search(r"\bLR[- ]?\d+\b", question, re.IGNORECASE):
            return "shipment_lookup"
        return "knowledge_answer"

    def run(self, question: str, session_id: str) -> WorkflowResult:
        intent = self.classify_intent(question)
        sources = self.rag.retrieve(question, top_k=2)
        rag_context = self.rag.context_text(sources)
        memory_context = self.memory.build_context(session_id)

        action = None
        action_result = None

        if intent == "create_ticket":
            action = "create_ticket"
            action_result = self.tools.create_ticket(question)
            answer = (
                f"Ticket created successfully. Ticket ID: {action_result['ticket_id']}. "
                f"Issue: {action_result['issue_type']}, Customer: {action_result['customer']}, "
                f"LR No: {action_result.get('lr_no') or 'not provided'}, Priority: {action_result['priority']}."
            )
            self.memory.add_turn(session_id, question, answer, intent)
            return WorkflowResult(answer, intent, action, action_result, sources, used_llm=False)

        if intent == "employee_lookup":
            action = "fetch_employee"
            employee = self.tools.fetch_employee(question)
            if employee:
                action_result = employee
                answer = (
                    f"Employee found: {employee['name']} ({employee['emp_code']}) works in "
                    f"{employee['department']} at {employee['branch']} branch as {employee['role']}. "
                    f"Status: {employee['status']}. Email: {employee['email']}."
                )
            else:
                action_result = {"message": "No matching employee found"}
                answer = "I could not find a matching employee in the mock employee database. Please provide an employee code or full name."
            self.memory.add_turn(session_id, question, answer, intent)
            return WorkflowResult(answer, intent, action, action_result, sources, used_llm=False)

        if intent == "generate_report":
            action = "generate_logistics_report"
            action_result = self.tools.generate_logistics_report()
            answer = (
                f"{action_result['report_name']}: total shipments {action_result['total_shipments']}, "
                f"delayed {action_result['delayed_shipments']}, delivered {action_result['delivered_shipments']}, "
                f"in transit {action_result['in_transit_shipments']}, average delay {action_result['average_delay_days']} days. "
                f"Recommended action: {action_result['recommended_action']}"
            )
            self.memory.add_turn(session_id, question, answer, intent)
            return WorkflowResult(answer, intent, action, action_result, sources, used_llm=False)

        if intent == "shipment_lookup":
            action = "query_shipment_file"
            shipment = self.tools.get_shipment(question)
            if shipment:
                action_result = shipment
                answer = (
                    f"Shipment {shipment['lr_no']} for {shipment['customer']} is currently {shipment['status']}. "
                    f"Route: {shipment['origin']} to {shipment['destination']}. Last scan: {shipment['last_scan']}. "
                    f"ETA: {shipment['eta']}. Delay days: {shipment['delay_days']}."
                )
            else:
                action_result = {"message": "Shipment not found"}
                answer = "I could not find this LR number in the mock shipment file. Please verify the LR number."
            self.memory.add_turn(session_id, question, answer, intent)
            return WorkflowResult(answer, intent, action, action_result, sources, used_llm=False)

        prompt = f"""
You are an enterprise logistics AI assistant. Answer the user's question using only the internal context below.
Be concise, practical, and business-friendly. If the context is insufficient, say what information is needed.

Conversation memory:
{memory_context}

Internal knowledge context:
{rag_context}

User question:
{question}
""".strip()

        llm_answer = self.llm.generate(prompt)
        if llm_answer:
            answer = llm_answer
            used_llm = True
        elif sources:
            answer = self._fallback_answer(question, sources)
            used_llm = False
        else:
            answer = (
                "I do not have enough internal context to answer confidently. "
                "Please provide shipment number, customer, branch, or the specific business process."
            )
            used_llm = False

        self.memory.add_turn(session_id, question, answer, intent)
        return WorkflowResult(answer, intent, action, action_result, sources, used_llm)

    @staticmethod
    def _fallback_answer(question: str, sources: List[dict]) -> str:
        best = sources[0]
        return (
            f"Based on internal knowledge, {best['content']} "
            f"Source used: {best['title']} ({best['id']})."
        )
