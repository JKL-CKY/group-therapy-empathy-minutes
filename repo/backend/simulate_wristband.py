import asyncio
import aiohttp
import random
import json
from datetime import datetime
import argparse

API_BASE = "http://localhost:8000"


class WristbandSimulator:
    def __init__(self, session_id: int, member_id: int, member_name: str):
        self.session_id = session_id
        self.member_id = member_id
        self.member_name = member_name
        self.base_sc = random.uniform(3.0, 8.0)
        self.base_hrv = random.uniform(40.0, 70.0)
        self.current_emotion = "neutral"
        self.emotion_duration = 0

    def generate_physio_data(self):
        self.emotion_duration += 1
        if self.emotion_duration > random.randint(10, 30):
            emotions = ["happy", "calm", "connected", "neutral", "anxious", "sad"]
            weights = [0.2, 0.2, 0.2, 0.2, 0.1, 0.1]
            self.current_emotion = random.choices(emotions, weights=weights)[0]
            self.emotion_duration = 0

        emotion_effects = {
            "happy": {"sc": 1.5, "hrv": 5.0},
            "calm": {"sc": -1.0, "hrv": 8.0},
            "connected": {"sc": 0.5, "hrv": 6.0},
            "neutral": {"sc": 0.0, "hrv": 0.0},
            "anxious": {"sc": 3.0, "hrv": -10.0},
            "sad": {"sc": -0.5, "hrv": -5.0},
            "angry": {"sc": 4.0, "hrv": -8.0},
        }

        effect = emotion_effects.get(self.current_emotion, {"sc": 0, "hrv": 0})

        sc = max(1.0, min(20.0, self.base_sc + effect["sc"] + random.gauss(0, 0.5)))
        hrv = max(10.0, min(100.0, self.base_hrv + effect["hrv"] + random.gauss(0, 2.0)))

        voice_emotions = self._generate_voice_emotions(self.current_emotion)

        return {
            "member_id": self.member_id,
            "skin_conductance": round(sc, 2),
            "hrv": round(hrv, 2),
            "voice_emotion": voice_emotions,
        }

    def _generate_voice_emotions(self, dominant_emotion: str) -> dict:
        emotions = ["happy", "sad", "angry", "fearful", "calm", "anxious", "neutral", "connected"]
        weights = {}

        for e in emotions:
            if e == dominant_emotion:
                weights[e] = random.uniform(0.4, 0.6)
            else:
                weights[e] = random.uniform(0.02, 0.1)

        total = sum(weights.values())
        normalized = {k: round(v / total, 4) for k, v in weights.items()}

        return normalized

    async def send_data(self, session: aiohttp.ClientSession):
        data = self.generate_physio_data()
        try:
            async with session.post(
                f"{API_BASE}/sessions/{self.session_id}/emotion",
                json=data
            ) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {self.member_name}: "
                          f"SC={data['skin_conductance']:.2f}, HRV={data['hrv']:.2f}, "
                          f"Emotion={result.get('aggregated_emotion', 'N/A')}, "
                          f"Score={result.get('emotion_score', 0):.2f}")
                    return True
                else:
                    print(f"Error sending data: {resp.status}")
                    return False
        except Exception as e:
            print(f"Connection error: {e}")
            return False


async def create_session(title: str, facilitator: str) -> int:
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{API_BASE}/sessions",
            json={"title": title, "facilitator": facilitator}
        ) as resp:
            data = await resp.json()
            print(f"Created session: {data['id']} - {data['title']}")
            return data["id"]


async def add_members(session_id: int, member_names: list) -> dict:
    members = {}
    async with aiohttp.ClientSession() as session:
        for name in member_names:
            async with session.post(
                f"{API_BASE}/sessions/{session_id}/members",
                json={"name": name}
            ) as resp:
                data = await resp.json()
                members[data["id"]] = name
                print(f"Added member: {name} (ID: {data['id']})")
    return members


async def run_simulation(session_id: int, members: dict, duration: int = 60, interval: float = 2.0):
    simulators = [
        WristbandSimulator(session_id, member_id, name)
        for member_id, name in members.items()
    ]

    print(f"\nStarting simulation for session {session_id}...")
    print(f"Members: {list(members.values())}")
    print(f"Duration: {duration}s, Interval: {interval}s\n")

    async with aiohttp.ClientSession() as session:
        start_time = asyncio.get_event_loop().time()
        while (asyncio.get_event_loop().time() - start_time) < duration:
            tasks = [sim.send_data(session) for sim in simulators]
            await asyncio.gather(*tasks)
            await asyncio.sleep(interval)

    print(f"\nSimulation completed for session {session_id}")


async def main():
    parser = argparse.ArgumentParser(description="Wristband Emotion Data Simulator")
    parser.add_argument("--action", choices=["create", "simulate"], default="create",
                        help="Action to perform")
    parser.add_argument("--session-id", type=int, help="Session ID for simulation")
    parser.add_argument("--title", default="团体心理辅导", help="Session title")
    parser.add_argument("--facilitator", default="李老师", help="Facilitator name")
    parser.add_argument("--members", nargs="+",
                        default=["小明", "小红", "小华", "小丽", "小强"],
                        help="List of member names")
    parser.add_argument("--duration", type=int, default=120,
                        help="Simulation duration in seconds")
    parser.add_argument("--interval", type=float, default=2.0,
                        help="Data send interval in seconds")

    args = parser.parse_args()

    if args.action == "create":
        session_id = await create_session(args.title, args.facilitator)
        members = await add_members(session_id, args.members)
        print(f"\nSession created successfully!")
        print(f"Session ID: {session_id}")
        print(f"To start simulation, run:")
        print(f"  python simulate_wristband.py --action simulate --session-id {session_id}")
    else:
        if not args.session_id:
            print("Error: --session-id is required for simulate action")
            return

        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE}/sessions/{args.session_id}/members") as resp:
                members_data = await resp.json()
                members = {m["id"]: m["name"] for m in members_data}

        await run_simulation(args.session_id, members, args.duration, args.interval)


if __name__ == "__main__":
    asyncio.run(main())
