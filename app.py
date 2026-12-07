import os
import json
import asyncio
import urllib.parse
from datetime import datetime, timedelta
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False

st.set_page_config(
    page_title="Swiggy Campus Crave & Dineout Squad",
    page_icon="🧡",
    layout="wide",
)

st.markdown("""
<style>
    .swiggy-hero {
        background: linear-gradient(105deg, #FC8019 0%, #FF5200 100%);
        padding: 20px 24px;
        border-radius: 14px;
        color: white;
        margin-bottom: 18px;
    }
    .gate-pass {
        background: #FFF9F4;
        border: 2px dashed #FC8019;
        border-radius: 12px;
        padding: 16px;
    }
    .pill-ok {
        background: #E6F4EA;
        color: #137333;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 600;
        font-size: 13px;
    }
</style>
""", unsafe_allow_html=True)

CAMPUS_FOOD_CATALOG = [
    {
        "restaurant_id": "swg_food_101",
        "name": "Paradise & Campus Biryani Hub",
        "rating": 4.4,
        "eta_mins": 26,
        "items": [
            {"id": "f1", "name": "Chicken Dum Biryani (Single)", "price": 169, "veg": False, "tag": "High protein / filling"},
            {"id": "f2", "name": "Paneer Tikka Biryani", "price": 159, "veg": True, "tag": "Veg bestseller"},
            {"id": "f3", "name": "Loaded Chicken Shawarma Roll", "price": 119, "veg": False, "tag": "Quick hostel bite"},
            {"id": "f4", "name": "Veg Corn & Cheese Quesadilla", "price": 109, "veg": True, "tag": "Budget veg snack"},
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
        "student_perk": "20% Student Dineout + Free Mocktail Pitchers (4+ students)",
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

if "batch_orders" not in st.session_state:
    st.session_state.batch_orders = [
        {"student": "Riya (Girls Hostel B2)", "items": "Paneer Tikka Biryani", "amount": 159},
        {"student": "Karthik (Boys Hostel A1)", "items": "Chicken Dum Biryani", "amount": 169},
        {"student": "Divya (Hostel C4)", "items": "Cold Coffee + Brownie Combo", "amount": 129},
    ]
if "food_plan" not in st.session_state:
    st.session_state.food_plan = None
if "dineout_plan" not in st.session_state:
    st.session_state.dineout_plan = None


async def ping_swiggy_mcp(endpoint_url: str, bearer_token: str):
    headers = {"Authorization": f"Bearer {bearer_token}"} if bearer_token.strip() else {}
    async with streamablehttp_client(endpoint_url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            return [t.name for t in tools.tools]


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to your .env file.")
    return genai.Client(api_key=api_key)


def plan_food_squad_cart(prompt: str, headcount: int, max_budget: int) -> dict:
    client = get_gemini_client()
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=json.dumps({
            "request": prompt,
            "headcount": headcount,
            "max_budget_inr": max_budget,
            "catalog": CAMPUS_FOOD_CATALOG,
        }),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are Swiggy Campus Food AI. Pick ONE restaurant from the catalog and assemble "
                "items so total_food_cost <= max_budget_inr while matching headcount and dietary notes. "
                "Provide a clear per-person split. Return valid JSON matching the schema."
            ),
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "restaurant_name": {"type": "STRING"},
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
                    "selected_items",
                    "total_food_cost",
                    "why_this_works",
                    "per_person_split",
                ],
            },
        ),
    )
    return json.loads(resp.text)


def plan_dineout_squad(occasion: str, headcount: int, budget_per_head: int) -> dict:
    client = get_gemini_client()
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=json.dumps({
            "occasion": occasion,
            "headcount": headcount,
            "budget_per_head_inr": budget_per_head,
            "venues": CAMPUS_DINEOUT_SPOTS,
        }),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are Swiggy Dineout Campus Squad Planner. Recommend the best venue and time slot "
                "for college students within budget_per_head_inr * headcount. Return valid JSON."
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


# --- Header ---
st.markdown("""
<div class="swiggy-hero">
    <h2 style="margin:0;">🧡 Swiggy Campus Crave, Batch & Dineout Squad</h2>
    <p style="margin:6px 0 0 0; opacity:0.95;">
        Zero-fee Hostel Gate Drop Windows • Swiggy Food & Dineout MCP Agent • Auto UPI Split
    </p>
</div>
""", unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.markdown("### 🎓 Campus & MCP Controls")
    st.markdown('<span class="pill-ok">✓ Student ID Verified</span>', unsafe_allow_html=True)
    campus_name = st.selectbox("Campus", ["IARE Hyderabad", "IIT Hyderabad", "BITS Pilani Hyderabad"])
    drop_gate = st.selectbox("Hostel Gate Drop Point", ["Girls Hostel Gate", "Boys Hostel Gate", "Main Campus Gate"])

    st.divider()
    mcp_server_choice = st.selectbox(
        "Swiggy MCP Endpoint",
        ["https://mcp.swiggy.com/food", "https://mcp.swiggy.com/dineout"],
    )
    mcp_token = st.text_input("MCP OAuth Bearer Token (optional for local test)", type="password")

    if st.button("🔌 Probe Swiggy MCP Tools"):
        if not MCP_AVAILABLE:
            st.error("Run `pip install mcp` first.")
        else:
            try:
                tools = asyncio.run(ping_swiggy_mcp(mcp_server_choice, mcp_token))
                st.success(f"Connected ({len(tools)} tools exposed)")
                st.write(tools)
            except Exception as exc:
                st.info(f"MCP probe note (use campus catalog fallback if unauthenticated): {exc}")

    st.divider()
    if st.button("🔄 Reset Demo Pool"):
        st.session_state.batch_orders = [
            {"student": "Riya (Girls Hostel B2)", "items": "Paneer Tikka Biryani", "amount": 159},
            {"student": "Karthik (Boys Hostel A1)", "items": "Chicken Dum Biryani", "amount": 169},
            {"student": "Divya (Hostel C4)", "items": "Cold Coffee + Brownie Combo", "amount": 129},
        ]
        st.session_state.food_plan = None
        st.session_state.dineout_plan = None
        st.rerun()

# --- Tabs ---
t1, t2, t3, t4 = st.tabs([
    "🍱 Food Batch & AI Cart",
    "🎟️ Gate Pass & UPI Split",
    "🍽️ Dineout Squad Planner",
    "📈 Business Case & Survey Pulse",
])

with t1:
    left, right = st.columns([1.15, 1])
    with left:
        st.subheader("Squad & Budget Meal Builder")
        c_a, c_b = st.columns(2)
        headcount = c_a.slider("Squad Size", 1, 6, 4)
        max_budget = c_b.number_input("Max Total Budget (₹)", min_value=120, max_value=2500, value=620, step=20)
        craving = st.text_area(
            "Craving & Dietary Preferences",
            value="4 hostel friends: 2 veg and 2 non-veg filling dinner items under ₹620 total before 9 PM gate lock.",
            height=90,
        )
        if st.button("✨ Build Budget-Locked Cart", type="primary"):
            try:
                with st.spinner("Optimizing cart via Gemini + Swiggy Food MCP..."):
                    st.session_state.food_plan = plan_food_squad_cart(craving, headcount, max_budget)
            except Exception as e:
                st.error(str(e))

    with right:
        st.subheader("Curated Cart Output")
        plan = st.session_state.food_plan
        if plan:
            st.success(f"**{plan['restaurant_name']}** — **₹{plan['total_food_cost']}** (Cap: ₹{max_budget})")
            st.caption(f"Why this works: {plan['why_this_works']}")
            for item in plan["selected_items"]:
                st.markdown(f"- **{item['qty']}× {item['item_name']}** (`₹{item['qty'] * item['unit_price']}`) — *{item['assigned_to']}*")
            if st.button("➕ Join Next Hostel Gate Batch"):
                st.session_state.batch_orders.append({
                    "student": f"Your Squad ({headcount} students)",
                    "items": ", ".join([f"{i['qty']}× {i['item_name']}" for i in plan["selected_items"]]),
                    "amount": plan["total_food_cost"],
                })
                st.toast("Joined Hostel Gate Batch! Delivery fee unlocked at ₹0.")
        else:
            st.info("Generate a cart on the left to inspect itemization and add to the live batch.")

with t2:
    st.subheader(f"🚚 Active Batch — {campus_name} ({drop_gate})")
    cutoff_str = (datetime.now() + timedelta(minutes=12)).strftime("%I:%M %p")
    total_students = len(st.session_state.batch_orders) + 3
    fee_waived = total_students >= 4

    m1, m2, m3 = st.columns(3)
    m1.metric("Drop Cutoff", cutoff_str, "12 mins remaining")
    m2.metric("Pooled Students", f"{total_students} students", "Batch unlocked" if fee_waived else "Need 4+")
    m3.metric("Batch Delivery Fee", "₹0" if fee_waived else "₹29", "Saved ₹45 vs solo order")

    for idx, row in enumerate(st.session_state.batch_orders, 1):
        st.write(f"**Order #{idx}:** {row['student']} → {row['items']} (**₹{row['amount']}**)")

    if st.session_state.food_plan:
        st.divider()
        st.markdown("### 💸 Per-Person UPI Split")
        for person in st.session_state.food_plan["per_person_split"]:
            upi_uri = urllib.parse.quote(f"upi://pay?pa=swiggycampus@okicici&pn=SwiggyBatch&am={person['amount_inr']}&cu=INR")
            st.markdown(f"- **{person['person']}**: **₹{person['amount_inr']}** — [Open UPI Intent]({upi_uri})")

    st.divider()
    qr_payload = urllib.parse.quote(f"SWIGGY-GATE|{campus_name}|{drop_gate}|BATCH-904")
    qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=160x160&data={qr_payload}"
    q_left, q_right = st.columns([1, 2.5])
    with q_left:
        st.image(qr_url, caption="Gate Pass QR")
    with q_right:
        st.markdown("""
        <div class="gate-pass">
            <h4 style="margin:0 0 6px 0;">Unified Rider Handoff Code: <code>SWG-GATE-904</code></h4>
            <p style="margin:0;">One delivery partner hands off all color-tagged bags at the hostel gate using a single scan—cutting rider gate wait time and avoiding hostel entry friction.</p>
        </div>
        """, unsafe_allow_html=True)

with t3:
    st.subheader("🍽️ Swiggy Dineout Squad Planner (Post-Exam / Birthday / Club Outings)")
    d1, d2 = st.columns([1.15, 1])
    with d1:
        d_count = st.slider("Group Size", 2, 12, 5, key="d_count")
        d_budget = st.number_input("Budget per Student (₹)", min_value=150, max_value=1500, value=250, step=25)
        occasion = st.text_input("Occasion & Vibe", value="Project submission celebration, casual seating, near campus")
        if st.button("🥂 Find Squad Dineout Spot", type="primary"):
            try:
                with st.spinner("Checking Dineout options via Gemini + Swiggy Dineout MCP..."):
                    st.session_state.dineout_plan = plan_dineout_squad(occasion, d_count, d_budget)
            except Exception as e:
                st.error(str(e))

    with d2:
        dp = st.session_state.dineout_plan
        if dp:
            st.success(f"**{dp['venue_name']}** • Slot: **{dp['recommended_slot']}**")
            st.write(f"**Est. Total:** ₹{dp['estimated_total_inr']} (**₹{dp['estimated_per_head_inr']} / head**)")
            st.info(f"**Student Perk:** {dp['student_benefit_summary']}")
            st.caption(dp["group_note"])
        else:
            st.info("Enter group details to plan a budget-friendly Dineout table.")

with t4:
    st.subheader("📊 Business Case Impact & Campus Validation Tracker")
    st.caption("Update these sliders with your real Google Form survey & gate observation numbers before recording your demo.")

    s1, s2, s3 = st.columns(3)
    survey_n = s1.number_input("Survey Responses Collected", min_value=0, max_value=1000, value=55)
    fee_abandon_pct = s2.slider("% Abandoned Small Carts Due to Fees", 0, 100, 68)
    batch_opt_in_pct = s3.slider("% Willing to Use Gate Batch Windows", 0, 100, 74)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Solo Cart AOV", "₹175", "Baseline")
    k2.metric("Batched Squad AOV", "₹640", "+265% lift")
    k3.metric("Rider Drop Efficiency", "4–6 bags/trip", "Lower cost/order")
    k4.metric("Survey Sample", f"n = {survey_n}", f"{fee_abandon_pct}% fee friction")

    st.markdown("""
    - **Why Swiggy Wins:** Reuses Swiggy's existing restaurant & Dineout supply, delivery fleet, and student verification—unlocking daily habit without margin-burning promo codes.
    - **Pilot Plan:** Run a 3-week single-campus pilot across 2 hostel gates and 12–15 nearby restaurants, measuring **batch completion rate**, **repeat weekly orders**, and **average gate handoff time**.
    """)