import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import { sessionAPI } from '../api';

const Home = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [title, setTitle] = useState('');
  const [facilitator, setFacilitator] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    try {
      const res = await sessionAPI.list();
      setSessions(res.data);
    } catch (error) {
      console.error('Error loading sessions:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!title.trim() || !facilitator.trim()) return;

    try {
      const res = await sessionAPI.create({ title, facilitator });
      navigate(`/session/${res.data.id}`);
    } catch (error) {
      console.error('Error creating session:', error);
    }
  };

  const handleSessionClick = (session) => {
    if (session.status === 'in_progress') {
      navigate(`/session/${session.id}`);
    } else {
      navigate(`/session/${session.id}/summary`);
    }
  };

  const getStatusText = (status) => {
    return status === 'in_progress' ? '进行中' : '已完成';
  };

  return (
    <div className="home-container">
      <div className="home-card">
        <h1 className="home-title">🌸 共情花园</h1>
        <p className="home-subtitle">团体心理辅导情绪可视化与纪要系统</p>

        <form onSubmit={handleCreate} className="create-form">
          <input
            type="text"
            placeholder="会议主题"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <input
            type="text"
            placeholder="带领老师"
            value={facilitator}
            onChange={(e) => setFacilitator(e.target.value)}
          />
          <button type="submit">创建会议</button>
        </form>

        <div className="session-list">
          <h3 style={{ color: '#333', marginBottom: '15px' }}>历史会议</h3>

          {loading ? (
            <div style={{ textAlign: 'center', color: '#999', padding: '30px' }}>
              加载中...
            </div>
          ) : sessions.length === 0 ? (
            <div style={{ textAlign: 'center', color: '#999', padding: '30px' }}>
              暂无会议记录
            </div>
          ) : (
            sessions.map((session) => (
              <div
                key={session.id}
                className="session-item"
                onClick={() => handleSessionClick(session)}
              >
                <div>
                  <div style={{ fontWeight: '600', color: '#333', marginBottom: '5px' }}>
                    {session.title}
                  </div>
                  <div style={{ fontSize: '13px', color: '#999' }}>
                    带领者: {session.facilitator} · {format(new Date(session.start_time), 'yyyy-MM-dd HH:mm')}
                  </div>
                </div>
                <div>
                  <span className={`status-badge status-${session.status}`}>
                    {getStatusText(session.status)}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};

export default Home;
