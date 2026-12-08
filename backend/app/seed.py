"""Demo catalogue: fictional hotels, deterministic prices and dates."""

import random
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Departure, MealPlan, Tour

_TOURS: list[tuple[str, str, str, int, MealPlan, str]] = [
    ("Турция", "Анталья", "Lara Sun Resort", 5, MealPlan.AI, "Первая линия, песчаный пляж, аквапарк."),
    ("Турция", "Кемер", "Pine Valley Hotel", 4, MealPlan.AI, "Отель у гор, тихий галечный пляж."),
    ("Турция", "Аланья", "Kleo Beach", 3, MealPlan.HB, "Недорогой отель в центре, 200 м до моря."),
    ("Египет", "Шарм-эль-Шейх", "Coral Garden Resort", 5, MealPlan.AI, "Коралловый риф у отеля, снорклинг."),
    ("Египет", "Хургада", "Red Sea Palms", 4, MealPlan.AI, "Семейный отель с детским клубом."),
    ("ОАЭ", "Дубай", "Marina View Hotel", 4, MealPlan.BB, "Рядом с метро и набережной Дубай Марина."),
    ("ОАЭ", "Рас-эль-Хайма", "Al Hamra Beach", 5, MealPlan.HB, "Собственный пляж и гольф-поле."),
    ("Таиланд", "Пхукет", "Kata Lagoon", 4, MealPlan.BB, "Пляж Ката, бассейн с видом на залив."),
    ("Таиланд", "Паттайя", "Jomtien Garden", 3, MealPlan.RO, "Бюджетный вариант для активного отдыха."),
    ("Вьетнам", "Нячанг", "Bamboo Bay Resort", 4, MealPlan.BB, "Номера с видом на море, спа."),
    ("Грузия", "Батуми", "Old Boulevard Hotel", 4, MealPlan.BB, "Центр города, 5 минут до моря."),
    ("Мальдивы", "Атолл Мале", "Lagoon Villas", 5, MealPlan.HB, "Виллы над водой, трансфер на гидросамолёте."),
]

_BASE_PRICE = {3: 230_000, 4: 330_000, 5: 470_000}
_COUNTRY_FACTOR = {"Мальдивы": 2.6, "ОАЭ": 1.3, "Таиланд": 1.4, "Вьетнам": 1.3}


async def seed_if_empty(session: AsyncSession, today: date) -> bool:
    if await session.scalar(select(func.count()).select_from(Tour)):
        return False

    rng = random.Random(42)
    for country, city, hotel, stars, meal, description in _TOURS:
        tour = Tour(
            title=f"{city}, {hotel}",
            country=country,
            city=city,
            hotel=hotel,
            stars=stars,
            meal=meal,
            description=description,
        )
        session.add(tour)
        for _ in range(6):
            nights = rng.choice([5, 6, 7, 9, 10, 12])
            price = _BASE_PRICE[stars] * _COUNTRY_FACTOR.get(country, 1.0) * (1 + nights / 10)
            tour.departures.append(
                Departure(
                    start_date=today + timedelta(days=rng.randint(3, 75)),
                    nights=nights,
                    departure_city=rng.choice(["Алматы", "Астана"]),
                    price_per_adult=int(round(price * rng.uniform(0.9, 1.15), -3)),
                    seats_total=rng.choice([6, 8, 10, 12]),
                    seats_booked=rng.randint(0, 4),
                )
            )
    await session.commit()
    return True
