from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class BusinessTools:
    """Mock enterprise tools that simulate API/database actions."""

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.employee_path = self.data_dir / "employees.json"
        self.shipment_path = self.data_dir / "shipments.json"
        self.ticket_path = self.data_dir / "tickets.json"

    def _read_json(self, path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_json(self, path: Path, data: Any) -> None:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def create_ticket(self, question: str) -> Dict[str, Any]:
        docket_match = re.search(r"\b(?:LR|CN|DCKT|DOCKET)[- ]?\d+\b", question, re.IGNORECASE)
        customer_match = re.search(r"customer\s+([A-Za-z0-9 &.-]+?)(?:\.|,|\s+docket|\s+lr|\s+is|\s+has|$)", question, re.IGNORECASE)

        lr_no = docket_match.group(0).upper().replace(" ", "") if docket_match else None
        customer = customer_match.group(1).strip().upper() if customer_match else "UNKNOWN"

        priority = "HIGH" if any(word in question.lower() for word in ["urgent", "critical", "priority", "escalate"]) else "MEDIUM"
        issue_type = "Shipment Delay" if any(word in question.lower() for word in ["delay", "delayed", "late"]) else "General Support"

        ticket = {
            "ticket_id": f"TKT-{uuid.uuid4().hex[:8].upper()}",
            "issue_type": issue_type,
            "customer": customer,
            "lr_no": lr_no,
            "priority": priority,
            "status": "OPEN",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source": "AI Assistant",
            "summary": question.strip(),
        }

        tickets = self._read_json(self.ticket_path)
        tickets.append(ticket)
        self._write_json(self.ticket_path, tickets)
        return ticket

    def fetch_employee(self, question: str) -> Optional[Dict[str, Any]]:
        employees: List[Dict[str, Any]] = self._read_json(self.employee_path)
        code_match = re.search(r"\b\d{4,6}\b", question)
        lowered_question = question.lower()

        if code_match:
            code = code_match.group(0)
            for emp in employees:
                if emp["emp_code"] == code:
                    return emp

        for emp in employees:
            if emp["name"].lower() in lowered_question or emp["email"].lower() in lowered_question:
                return emp

        return None

    def get_shipment(self, question: str) -> Optional[Dict[str, Any]]:
        shipments: List[Dict[str, Any]] = self._read_json(self.shipment_path)
        lr_match = re.search(r"\bLR[- ]?\d+\b", question, re.IGNORECASE)
        if not lr_match:
            return None
        lr_no = lr_match.group(0).upper().replace(" ", "")
        for shipment in shipments:
            if shipment["lr_no"].upper() == lr_no:
                return shipment
        return None

    def generate_logistics_report(self) -> Dict[str, Any]:
        shipments: List[Dict[str, Any]] = self._read_json(self.shipment_path)
        total = len(shipments)
        delayed = [item for item in shipments if item["status"].lower() == "delayed"]
        delivered = [item for item in shipments if item["status"].lower() == "delivered"]
        in_transit = [item for item in shipments if item["status"].lower() == "in transit"]
        avg_delay = round(sum(item["delay_days"] for item in shipments) / total, 2) if total else 0

        return {
            "report_name": "Daily Logistics Operations Snapshot",
            "total_shipments": total,
            "delayed_shipments": len(delayed),
            "delivered_shipments": len(delivered),
            "in_transit_shipments": len(in_transit),
            "average_delay_days": avg_delay,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "recommended_action": "Prioritize delayed shipments and share ETA updates with affected customers." if delayed else "No delay escalation required.",
        }
