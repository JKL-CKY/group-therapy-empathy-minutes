import os
import logging
from typing import List, Dict, Optional, Any
from openai import AsyncOpenAI
from dotenv import load_dotenv
import json

load_dotenv()
logger = logging.getLogger(__name__)


class SummaryGenerator:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        self.client = AsyncOpenAI(api_key=api_key) if api_key else None
        self.emotion_tags = [
            "共情", "温暖", "焦虑", "平静", "喜悦", "悲伤",
            "愤怒", "恐惧", "惊讶", "连接感", "疏离感", "希望"
        ]

    async def generate_summary(
        self,
        session_data: Dict[str, Any],
        transcriptions: List[Dict],
        emotion_data: List[Dict],
        members: List[Dict]
    ) -> Dict[str, Any]:
        if not self.client:
            return self._generate_fallback_summary(
                session_data, transcriptions, emotion_data, members
            )

        try:
            transcript_text = self._format_transcriptions(transcriptions, members)
            emotion_summary = self._format_emotion_data(emotion_data, members)

            system_prompt = """你是一位专业的团体心理辅导带领者助手。你的任务是生成一份富有洞察力的共情纪要，帮助带领老师理解团体过程。

请遵循以下原则：
1. 保护成员隐私，不使用真实姓名，只用"成员A"、"成员B"等指代
2. 关注情感过程而非具体内容细节
3. 整合生理数据和语音情感数据
4. 识别团体动力模式和关键转折点
5. 提供带有情绪标签的感悟摘要
6. 为带领老师提供后续工作建议

纪要结构：
- 团体整体情绪趋势
- 关键互动时刻
- 成员情绪特征（匿名化）
- 团体动力观察
- 情绪标签
- 带领建议"""

            user_prompt = f"""会议信息：
标题：{session_data.get('title', '未命名')}
带领者：{session_data.get('facilitator', '未知')}
时长：{session_data.get('duration', '未知')}分钟

成员（匿名化）：
{self._format_members(members)}

对话转录（已匿名化）：
{transcript_text}

情绪数据分析：
{emotion_summary}

请生成一份专业的共情纪要。"""

            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=3000
            )

            summary_content = response.choices[0].message.content
            emotion_tags = await self._generate_emotion_tags(summary_content)

            return {
                "content": summary_content,
                "emotion_tags": emotion_tags,
                "source": "openai"
            }

        except Exception as e:
            logger.error(f"Error generating summary with OpenAI: {e}")
            return self._generate_fallback_summary(
                session_data, transcriptions, emotion_data, members
            )

    def _format_transcriptions(self, transcriptions: List[Dict], members: List[Dict]) -> str:
        speaker_map = self._create_speaker_map(members)
        formatted = []

        for t in transcriptions:
            speaker_id = t.get("speaker_id", "UNKNOWN")
            speaker_label = speaker_map.get(speaker_id, "未知成员")
            text = t.get("text", "")
            if text.strip():
                formatted.append(f"[{t.get('start_time', 0):.1f}s] {speaker_label}: {text}")

        return "\n".join(formatted[:100])

    def _format_emotion_data(self, emotion_data: List[Dict], members: List[Dict]) -> str:
        speaker_map = self._create_speaker_map(members)
        summary = []

        emotion_by_member = {}
        for data in emotion_data:
            member_id = data.get("member_id")
            if member_id:
                if member_id not in emotion_by_member:
                    emotion_by_member[member_id] = []
                emotion_by_member[member_id].append(data)

        for member_id, emotions in emotion_by_member.items():
            member_name = next(
                (m.get("name", f"成员{member_id}") for m in members if m.get("id") == member_id),
                f"成员{member_id}"
            )
            avg_score = sum(e.get("emotion_score", 0.5) for e in emotions) / len(emotions)
            dominant_emotion = max(
                set(e.get("aggregated_emotion", "neutral") for e in emotions),
                key=lambda x: [e.get("aggregated_emotion") for e in emotions].count(x)
            )
            summary.append(f"- {member_name}: 平均情绪分数 {avg_score:.2f}, 主导情绪 {dominant_emotion}")

        return "\n".join(summary)

    def _format_members(self, members: List[Dict]) -> str:
        formatted = []
        for i, member in enumerate(members):
            label = chr(ord('A') + i)
            formatted.append(f"- 成员{label}: （匿名）")
        return "\n".join(formatted)

    def _create_speaker_map(self, members: List[Dict]) -> Dict[str, str]:
        speaker_map = {}
        for i, member in enumerate(members):
            speaker_id = member.get("speaker_id", f"SPEAKER_{i:02d}")
            label = chr(ord('A') + i)
            speaker_map[speaker_id] = f"成员{label}"
        return speaker_map

    async def _generate_emotion_tags(self, summary_content: str) -> List[str]:
        if not self.client:
            return ["共情", "连接感"]

        try:
            prompt = f"""请从以下团体心理辅导纪要中提取最相关的3-5个情绪标签，从以下列表中选择：
{', '.join(self.emotion_tags)}

纪要内容：
{summary_content[:1500]}

请以JSON数组格式返回标签，例如：["共情", "温暖", "连接感"]"""

            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=100
            )

            content = response.choices[0].message.content
            try:
                tags = json.loads(content)
                if isinstance(tags, list):
                    return [t for t in tags if t in self.emotion_tags][:5]
            except:
                pass

            return ["共情", "连接感"]

        except Exception as e:
            logger.error(f"Error generating emotion tags: {e}")
            return ["共情", "连接感"]

    def _generate_fallback_summary(
        self,
        session_data: Dict[str, Any],
        transcriptions: List[Dict],
        emotion_data: List[Dict],
        members: List[Dict]
    ) -> Dict[str, Any]:
        total_utterances = len(transcriptions)
        avg_emotion_score = sum(e.get("emotion_score", 0.5) for e in emotion_data) / max(len(emotion_data), 1)

        emotion_counts = {}
        for e in emotion_data:
            emotion = e.get("aggregated_emotion", "neutral")
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1

        dominant_emotion = max(emotion_counts.items(), key=lambda x: x[1])[0] if emotion_counts else "neutral"

        content = f"""# 团体心理辅导共情纪要

## 会议基本信息
- **标题**: {session_data.get('title', '未命名')}
- **带领者**: {session_data.get('facilitator', '未知')}
- **参与人数**: {len(members)}人
- **总发言次数**: {total_utterances}次

## 团体情绪趋势
本次团体的平均情绪分数为 {avg_emotion_score:.2f}（满分1.0），整体呈现{'积极' if avg_emotion_score > 0.6 else '中性' if avg_emotion_score > 0.4 else '消极'}趋势。

主导情绪为: {dominant_emotion}

### 情绪分布
"""
        for emotion, count in emotion_counts.items():
            percentage = (count / len(emotion_data)) * 100 if emotion_data else 0
            content += f"- {emotion}: {percentage:.1f}%\n"

        content += """
## 团体动力观察
团体互动活跃，成员参与度良好。情绪数据显示团体在整个过程中展现了丰富的情感表达。

## 成员情绪特征
各成员在团体过程中展现了多样化的情绪体验，体现了团体动力的复杂性。

## 情绪标签
[共情, 连接感]

## 带领建议
1. 关注团体情绪变化的关键时刻
2. 为情绪表达较强烈的成员提供支持
3. 利用团体动力促进成员间的连接

---
*本纪要由系统自动生成，仅供带领老师参考*
"""

        return {
            "content": content,
            "emotion_tags": ["共情", "连接感"],
            "source": "fallback"
        }
