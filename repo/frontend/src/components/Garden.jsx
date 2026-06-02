import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Flower from './Flower';
import { sessionAPI, memberAPI, emotionAPI, createWebSocket } from '../api';

const emotionEmoji = {
  happy: '😊',
  connected: '🤗',
  calm: '😌',
  surprised: '😮',
  neutral: '😐',
  anxious: '😰',
  sad: '😢',
  fearful: '😨',
  angry: '😠',
  disgust: '🤢',
};

const Garden = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState(null);
  const [members, setMembers] = useState([]);
  const [memberEmotions, setMemberEmotions] = useState({});
  const [groupEmotion, setGroupEmotion] = useState({
    group_emotion_score: 0.5,
    dominant_emotion: 'neutral',
    member_emotions: {},
  });
  const [ws, setWs] = useState(null);

  useEffect(() => {
    const loadSession = async () => {
      try {
        const [sessionRes, membersRes, groupRes] = await Promise.all([
          sessionAPI.get(sessionId),
          memberAPI.list(sessionId),
          sessionAPI.getGroupEmotion(sessionId),
        ]);
        setSession(sessionRes.data);
        setMembers(membersRes.data);
        setGroupEmotion(groupRes.data);
      } catch (error) {
        console.error('Error loading session:', error);
      }
    };
    loadSession();
  }, [sessionId]);

  useEffect(() => {
    const websocket = createWebSocket(sessionId);
    setWs(websocket);

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'emotion_update') {
        setMemberEmotions((prev) => ({
          ...prev,
          [data.member_id]: {
            emotion: data.emotion,
            score: data.score,
            timestamp: data.timestamp,
          },
        }));
      }
    };

    websocket.onclose = () => {
      console.log('WebSocket disconnected');
    };

    return () => {
      websocket.close();
    };
  }, [sessionId]);

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const res = await sessionAPI.getGroupEmotion(sessionId);
        setGroupEmotion(res.data);
      } catch (error) {
        console.error('Error updating group emotion:', error);
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [sessionId]);

  const handleFinalize = async () => {
    try {
      await sessionAPI.finalize(sessionId);
      navigate(`/session/${sessionId}/summary`);
    } catch (error) {
      console.error('Error finalizing session:', error);
    }
  };

  const getScoreColor = (score) => {
    if (score >= 0.7) return '#27AE60';
    if (score >= 0.5) return '#F39C12';
    return '#E74C3C';
  };

  const getMemberEmotion = (memberId) => {
    const memberData = groupEmotion.member_emotions?.[memberId] || {};
    const latestEmotion = memberEmotions[memberId];
    return {
      emotion: latestEmotion?.emotion || memberData.emotion || 'neutral',
      score: latestEmotion?.score ?? memberData.score ?? 0.5,
    };
  };

  if (!session) {
    return (
      <div className="garden-container">
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
          <div style={{ color: 'white', fontSize: '24px' }}>加载中...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
      <div className="session-header">
        <div>
          <h1 className="session-title">🌸 {session.title}</h1>
          <div style={{ color: '#666', fontSize: '14px', marginTop: '5px' }}>
            带领者: {session.facilitator} | 状态: 进行中
          </div>
        </div>
        <div className="session-actions">
          <button onClick={handleFinalize}>
            结束会议并生成纪要
          </button>
        </div>
      </div>

      <div className="garden-container">
        <div className="sun" />

        <div
          className="cloud"
          style={{
            top: '60px',
            width: '100px',
            height: '40px',
            animationDelay: '0s',
          }}
        />
        <div
          className="cloud"
          style={{
            top: '100px',
            width: '80px',
            height: '30px',
            animationDelay: '-10s',
          }}
        />

        <div className="group-info">
          <h3>🌼 团体情绪指数</h3>
          <div
            className="group-score"
            style={{
              color: getScoreColor(groupEmotion.group_emotion_score),
              background: `${getScoreColor(groupEmotion.group_emotion_score)}15`,
            }}
          >
            {Math.round(groupEmotion.group_emotion_score * 100)}%
          </div>
          <div className="dominant-emotion">
            {emotionEmoji[groupEmotion.dominant_emotion] || '🌿'} 主导情绪: {groupEmotion.dominant_emotion || '中性'}
          </div>
        </div>

        <div className="flowers-container">
          {members.map((member) => {
            const { emotion, score } = getMemberEmotion(member.id);
            return (
              <Flower
                key={member.id}
                member={member}
                emotion={emotion}
                emotionScore={score}
                size={120}
              />
            );
          })}

          {members.length === 0 && (
            <div style={{ color: '#666', fontSize: '16px', textAlign: 'center', width: '100%' }}>
              暂无成员数据...
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Garden;
