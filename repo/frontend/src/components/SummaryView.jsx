import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { sessionAPI } from '../api';

const SummaryView = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState(null);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, [sessionId]);

  const loadData = async () => {
    try {
      const [sessionRes, summaryRes] = await Promise.all([
        sessionAPI.get(sessionId),
        sessionAPI.getSummary(sessionId),
      ]);
      setSession(sessionRes.data);
      setSummary(summaryRes.data);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const renderMarkdown = (content) => {
    return { __html: content
      .replace(/^### (.*$)/gm, '<h3>$1</h3>')
      .replace(/^## (.*$)/gm, '<h2>$1</h2>')
      .replace(/^# (.*$)/gm, '<h1>$1</h1>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/^- (.*$)/gm, '<li>$1</li>')
      .replace(/(<li>.*<\/li>)/s, (match) => `<ul>${match}</ul>`)
      .replace(/\n/g, '<br/>')
    };
  };

  if (loading) {
    return (
      <div className="summary-container">
        <div style={{ textAlign: 'center', color: 'white', fontSize: '20px', padding: '100px' }}>
          正在生成纪要...
        </div>
      </div>
    );
  }

  return (
    <div className="summary-container">
      <div className="summary-card">
        <div className="summary-header">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h1 className="summary-title">📋 {session?.title || '会议纪要'}</h1>
            <button
              onClick={() => navigate('/')}
              style={{
                padding: '8px 20px',
                border: 'none',
                borderRadius: '8px',
                background: '#667eea',
                color: 'white',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              返回首页
            </button>
          </div>
          <div style={{ color: '#666', marginTop: '10px' }}>
            带领者: {session?.facilitator || '未知'}
          </div>
        </div>

        {summary?.emotion_tags && summary.emotion_tags.length > 0 && (
          <div className="summary-tags">
            {summary.emotion_tags.map((tag, index) => (
              <span key={index} className="summary-tag">
                #{tag}
              </span>
            ))}
          </div>
        )}

        <div
          className="summary-content"
          dangerouslySetInnerHTML={renderMarkdown(summary?.content || '')}
        />

        {summary?.sent_to_facilitator && (
          <div style={{
            marginTop: '30px',
            padding: '15px',
            background: '#e8f5e9',
            borderRadius: '8px',
            color: '#2e7d32',
            fontSize: '14px',
          }}>
            ✅ 纪要已发送至带领老师邮箱
          </div>
        )}
      </div>
    </div>
  );
};

export default SummaryView;
