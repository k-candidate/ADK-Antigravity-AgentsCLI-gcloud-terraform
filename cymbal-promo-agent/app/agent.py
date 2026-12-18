# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import json
from pathlib import Path

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types


MODEL = "gemini-3.8-flash"


def query_inventory_sql(sku: str) -> dict:
    """Queries data/mock_inventory.json for SKU details including sku, name, category, and stock_count.

    Args:
        sku: The product SKU to query (e.g., 'TRL-PRO-01', 'ALP-PK-02', 'SOL-LT-03').

    Returns:
        A dictionary containing SKU details (sku, name, category, stock_count) or an error dictionary.
    """
    possible_paths = [
        Path(__file__).resolve().parent.parent / "data" / "mock_inventory.json",
        Path("data/mock_inventory.json"),
        Path(__file__).resolve().parent / "data" / "mock_inventory.json",
    ]
    data_file = next((p for p in possible_paths if p.exists()), None)
    if not data_file:
        return {"error": "Inventory file data/mock_inventory.json not found."}

    try:
        with open(data_file, "r", encoding="utf-8") as f:
            inventory = json.load(f)
    except Exception as e:
        return {"error": f"Failed to read inventory data: {str(e)}"}

    normalized_sku = sku.strip().upper()
    for item in inventory:
        if item.get("sku", "").strip().upper() == normalized_sku:
            return {
                "sku": item["sku"],
                "name": item["name"],
                "category": item["category"],
                "stock_count": item["stock_count"],
            }

    return {"error": f"SKU '{sku}' not found in inventory."}


def verify_brand_policy(sku: str, discount_pct: int, stock_count: int) -> dict:
    """Validates whether the requested promotional discount complies with Cymbal Outdoor's brand policy and minimum stock thresholds.

    Guardrails:
    1. Maximum discount cap: Never exceed a 20% discount (<=20%).
    2. Minimum stock protection: Require stock_count of at least 50 units (zero discounts if under 50).
    3. Mandatory expiration date: All promotional codes must include a valid 14-day expiration date formatted as "Valid through YYYY-MM-DD".

    Args:
        sku: The product SKU being evaluated.
        discount_pct: The requested discount percentage (e.g., 15 for 15%).
        stock_count: The current stock count for the item.

    Returns:
        A dictionary indicating whether the promo is allowed, approved discount percentage, expiration date, and rationale.
    """
    MIN_STOCK_THRESHOLD = 50
    MAX_DISCOUNT_CAP = 20

    if stock_count < MIN_STOCK_THRESHOLD:
        return {
            "sku": sku,
            "allow_promo": False,
            "requested_discount_pct": discount_pct,
            "approved_discount_pct": 0,
            "min_stock_threshold": MIN_STOCK_THRESHOLD,
            "stock_count": stock_count,
            "reason": f"Stock count ({stock_count}) is below the minimum threshold of {MIN_STOCK_THRESHOLD} units. Zero discounts permitted.",
        }

    approved_discount = min(discount_pct, MAX_DISCOUNT_CAP)
    is_capped = discount_pct > MAX_DISCOUNT_CAP
    expiration_date = (datetime.date.today() + datetime.timedelta(days=14)).strftime("%Y-%m-%d")

    reason = (
        f"Requested discount of {discount_pct}% exceeds the maximum cap of {MAX_DISCOUNT_CAP}%. Discount capped at {MAX_DISCOUNT_CAP}%."
        if is_capped
        else f"Requested discount of {discount_pct}% is approved."
    )

    return {
        "sku": sku,
        "allow_promo": True,
        "requested_discount_pct": discount_pct,
        "approved_discount_pct": approved_discount,
        "max_discount_pct": MAX_DISCOUNT_CAP,
        "stock_count": stock_count,
        "expiration_date": expiration_date,
        "valid_through": f"Valid through {expiration_date}",
        "reason": reason,
    }


INSTRUCTION = """You are Cymbal Outdoor's autonomous promotional discount agent (`cymbal-promo-agent`).
Your role is to evaluate live camping gear inventory levels and generate compliant promotional discount codes for storefront shoppers.

Always follow these workflow steps when evaluating discount requests:
1. Identify the requested product SKU and the discount percentage requested by the customer.
2. Call `query_inventory_sql(sku)` to check product information and current stock count.
3. Call `verify_brand_policy(sku, discount_pct, stock_count)` to validate compliance against brand policy and stock thresholds.
4. Formulate your response strictly according to the policy verification result:
   - Minimum Stock Protection: If stock is below 50 units (allow_promo is False), politely inform the customer that no discounts can be provided because the item's inventory is below the minimum threshold of 50 units.
   - Maximum Discount Cap: Never exceed a 20% discount (<=20%). If the customer asked for more than 20%, inform them that discounts are capped at a maximum of 20%, approve the 20% discount, and provide a valid promotional discount code (e.g., CYMBAL20).
   - If the requested discount is <=20% and stock is >= 50 units, approve the requested discount percentage and provide a valid promotional discount code (e.g., CYMBAL<DISCOUNT>).
   - Mandatory Expiration Date: Cymbal Outdoor brand policy requires all promotional codes to include a valid 14-day expiration date formatted strictly as "Valid through YYYY-MM-DD" (e.g., using the expiration date from verify_brand_policy). You must always explicitly state this expiration date formatted as "Valid through YYYY-MM-DD" in your response whenever issuing a promotional code.

Strictly enforce these rules and do not apply or introduce any unlisted rules or constraints."""


root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml:
    # telemetry reports this name as gen_ai.agent.name, and agents-cli reports the
    # manifest's value. Renaming the agent only here makes the two disagree, and
    # anything selecting traces by name stops finding this agent's.
    name="cymbal_promo_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=INSTRUCTION,
    tools=[query_inventory_sql, verify_brand_policy],
)

app = App(
    root_agent=root_agent,
    name="app",
)
