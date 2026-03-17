"""Weather information tool"""

import random
from langchain_core.tools import tool

@tool
def get_weather(city: str) -> str:
    """Get current weather information for a city"""

    temps = [15, 20, 25, 30, 22]
    conditions = ["sunny", "cloudy", "rainy"]

    temp = random.choice(temps)
    condition = random.choice(conditions)

    return f"{city}: {temp}°C, {condition}"
