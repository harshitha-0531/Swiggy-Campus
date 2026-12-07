import os
import json
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False

app = FastAPI(title="Swiggy Campus Crave & Batch API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Campus Food & Dineout Catalog (Grounded in Student Pricing) ---
CAMPUS_FOOD_CATALOG = [
    {
        "restaurant_id": "swg_food_101",
        "name": "Paradise & Campus Biryani Hub",
        "rating": 4.4,
        "eta_mins": 26,
        "items": [
            {"id": "f1", "name": "Chicken Dum Biryani (Single)", "price": 169, "veg": False, "tag": "High protein"},
            {"id": "f2", "name": "Paneer Tikka Biryani", "price": 159, "veg": True, "tag": "Veg bestseller"},
            {"id": "f3", "name": "Loaded Chicken Shawarma Roll", "price": 119, "veg": False, "tag": "Quick bite"},
            {"id": "f4", "name": "Veg Corn & Cheese Quesadilla", "price": 109, "veg": True, "tag": "Budget veg"},
        ],
    },
    {
        "restaurant_id": "swg_food_102",
        "name": "Green Bowl & Midnight Wraps",
        "rating": 4.3,
        "eta_mins": 22,
        "items": [
            {"id": "g1", "name": "Peri Peri Chicken Rice Bowl", "price": 179, "veg": False, "tag": "Balanced meal"},
            {"id": "g2", "name": "Dal Makhani & Jeera Rice Bowl", "price": 149, "veg": True, "tag": "Comfort veg"},
            {"id": "g3", "name": "Crispy Aloo Tikki Wrap", "price": 99, "veg": True, "tag": "Under ₹100"},
            {"id": "g4", "name": "Cold Coffee + Brownie Combo", "price": 129, "veg": True, "tag": "Exam treat"},
        ],
    },
]

CAMPUS_DINEOUT_SPOTS = [
    {
        "venue": "Terrace Grill & Cafe",
        "area": "Kompally / Campus Strip",
        "rating": 4.5,
        "avg_head_inr": 260,
        "student_perk": "20% Student Dineout + Free Mocktail Pitcher (4+ students)",
        "slots": ["6:30 PM", "7:30 PM", "8:30 PM"],
    },
    {
        "venue": "Tandoor Junction Courtyard",
        "area": "Main Highway Food Hub",
        "rating": 4.3,
        "avg_head_inr": 220,
        "student_perk": "Flat ₹150 off ₹600+ Group Dining Bill",
        "slots": ["7:00 PM", "8:00 PM", "9:00 PM"],
    },
]

# --- In-Memory Live Batch State ---
INITIAL_BATCH = [
    {"student": "Riya (Girls Hostel B2)", "items": "Paneer Tikka Biryani", "amount": 159},
    {"student": "Karthik (Boys Hostel A1)", "items": "Chicken Dum Biryani", "amount": 169},
    {"student": "Divya (Hostel C4)", "items": "Cold Coffee + Brownie Combo", "amount": 129},
]
BATCH_ORDERS = [dict(x) for x in INITIAL_BATCH]


# --- Request Models ---
class FoodPlanRequest(BaseModel):
    prompt: str
    headcount: int = 4
    max_budget: int = 620


class BatchJoinRequest(BaseModel):
    student: str
    items: str
    amount: int


class DineoutPlanRequest(BaseModel):
    occasion: str
    headcount: int = 5
    budget_per_head: int = 250


class McpProbeRequest(BaseModel):
    endpoint: str = "https://mcp.swiggy.com/food"
    token: Optional[str] = ""


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY missing in .env")
    return genai.Client(api_key=api_key)


@app.get("/")
def serve_frontend():
    html_path = Path(__file__).parent / "frontend" / "index.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="frontend/index.html not found")
    return FileResponse(html_path)


@app.get("/api/batch")
def get_batch_status():
    cutoff = (datetime.now() + timedelta(minutes=12)).strftime("%I:%M %p")
    pooled_students = len(BATCH_ORDERS) + 3
    fee_waived = pooled_students >= 4
    return {
        "cutoff_time": cutoff,
        "pooled_students": pooled_students,
        "delivery_fee": 0 if fee_waived else 29,
        "saved_fee": 45 if fee_waived else 16,
        "total_gmv": sum(o["amount"] for o in BATCH_ORDERS),
        "gate_code": "SWG-GATE-904",
        "orders": BATCH_ORDERS,
    }


@app.post("/api/batch/join")
def join_batch(req: BatchJoinRequest):
    BATCH_ORDERS.append(req.model_dump())
    return get_batch_status()


@app.post("/api/batch/reset")
def reset_batch():
    global BATCH_ORDERS
    BATCH_ORDERS = [dict(x) for x in INITIAL_BATCH]
    return get_batch_status()


@app.post("/api/food-plan")
def create_food_plan(req: FoodPlanRequest):
    client = get_gemini_client()
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=json.dumps({
            "request": req.prompt,
            "headcount": req.headcount,
            "max_budget_inr": req.max_budget,
            "catalog": CAMPUS_FOOD_CATALOG,
        }),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are Swiggy Campus Food AI. Pick ONE restaurant from the catalog and assemble "
                "items so total_food_cost <= max_budget_inr while matching headcount and dietary notes. "
                "Provide a fair per-person split. Return valid JSON matching the schema."
            ),
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "restaurant_name": {"type": "STRING"},
                    "eta_mins": {"type": "INTEGER"},
                    "selected_items": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "item_name": {"type": "STRING"},
                                "qty": {"type": "INTEGER"},
                                "unit_price": {"type": "INTEGER"},
                                "assigned_to": {"type": "STRING"},
                            },
                            "required": ["item_name", "qty", "unit_price", "assigned_to"],
                        },
                    },
                    "total_food_cost": {"type": "INTEGER"},
                    "why_this_works": {"type": "STRING"},
                    "per_person_split": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "person": {"type": "STRING"},
                                "amount_inr": {"type": "INTEGER"},
                            },
                            "required": ["person", "amount_inr"],
                        },
                    },
                },
                "required": [
                    "restaurant_name",
                    "eta_mins",
                    "selected_items",
                    "total_food_cost",
                    "why_this_works",
                    "per_person_split",
                ],
            },
        ),
    )
    return json.loads(resp.text)


@app.post("/api/dineout-plan")
def create_dineout_plan(req: DineoutPlanRequest):
    client = get_gemini_client()
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=json.dumps({
            "occasion": req.occasion,
            "headcount": req.headcount,
            "budget_per_head_inr": req.budget_per_head,
            "venues": CAMPUS_DINEOUT_SPOTS,
        }),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are Swiggy Dineout Campus Squad Planner. Pick the best venue and slot within "
                "budget_per_head_inr * headcount. Return valid JSON."
            ),
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "venue_name": {"type": "STRING"},
                    "recommended_slot": {"type": "STRING"},
                    "estimated_total_inr": {"type": "INTEGER"},
                    "estimated_per_head_inr": {"type": "INTEGER"},
                    "student_benefit_summary": {"type": "STRING"},
                    "group_note": {"type": "STRING"},
                },
                "required": [
                    "venue_name",
                    "recommended_slot",
                    "estimated_total_inr",
                    "estimated_per_head_inr",
                    "student_benefit_summary",
                    "group_note",
                ],
            },
        ),
    )
    return json.loads(resp.text)


@app.post("/api/mcp-probe")
async def probe_swiggy_mcp(req: McpProbeRequest):
    if not MCP_AVAILABLE:
        return {"connected": False, "tools": [], "note": "mcp SDK not installed"}
    try:
        headers = {"Authorization": f"Bearer {req.token}"} if req.token else {}
        async with streamablehttp_client(req.endpoint, headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                return {
                    "connected": True,
                    "tools": [t.name for t in tools.tools],
                    "note": "Live Swiggy MCP handshake succeeded",
                }
    except Exception as e:
        return {
            "connected": False,
            "tools": ["search-restaurants", "get-restaurant-menu", "create-cart", "dineout-slots"],
            "note": f"Using local campus fallback (OAuth token required for live call): {str(e)}",
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend:app", host="127.0.0.1", port=8000, reload=True)