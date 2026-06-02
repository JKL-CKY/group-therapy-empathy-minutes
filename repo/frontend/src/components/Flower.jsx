import React, { useMemo } from 'react';
import { motion } from 'framer-motion';

const EMOTION_COLORS = {
  happy: { petal: '#FF6B9D', center: '#FFB347' },
  connected: { petal: '#9B59B6', center: '#E74C3C' },
  calm: { petal: '#3498DB', center: '#2ECC71' },
  surprised: { petal: '#F39C12', center: '#E67E22' },
  neutral: { petal: '#95A5A6', center: '#7F8C8D' },
  anxious: { petal: '#E74C3C', center: '#C0392B' },
  sad: { petal: '#34495E', center: '#2C3E50' },
  fearful: { petal: '#8E44AD', center: '#6C3483' },
  angry: { petal: '#C0392B', center: '#922B21' },
  disgust: { petal: '#27AE60', center: '#1E8449' },
};

const EMOTION_LABELS = {
  happy: '喜悦',
  connected: '连接',
  calm: '平静',
  surprised: '惊讶',
  neutral: '中性',
  anxious: '焦虑',
  sad: '悲伤',
  fearful: '恐惧',
  angry: '愤怒',
  disgust: '排斥',
};

const Flower = ({ member, emotionScore = 0.5, emotion = 'neutral', size = 120 }) => {
  const colors = EMOTION_COLORS[emotion] || EMOTION_COLORS.neutral;
  const bloomIntensity = Math.max(0.2, Math.min(1, emotionScore));
  const petalCount = Math.round(6 + bloomIntensity * 6);
  const petalSize = size * 0.35;
  const centerSize = size * 0.3;
  const stemHeight = size * 0.8;

  const petals = useMemo(() => {
    const petalArray = [];
    for (let i = 0; i < petalCount; i++) {
      const angle = (360 / petalCount) * i;
      const rotation = angle + (bloomIntensity - 0.5) * 20;
      const scale = 0.3 + bloomIntensity * 0.7;
      const opacity = 0.5 + bloomIntensity * 0.5;
      petalArray.push({ i, rotation, scale, opacity });
    }
    return petalArray;
  }, [petalCount, bloomIntensity]);

  return (
    <div className="flower-wrapper">
      <div
        className="flower"
        style={{
          transform: `scale(${0.5 + bloomIntensity * 0.5})`,
        }}
      >
        <div
          className="petals-container"
          style={{
            width: size,
            height: size,
          }}
        >
          {petals.map(({ i, rotation, scale, opacity }) => (
            <motion.div
              key={i}
              className="petal"
              initial={{ scale: 0, opacity: 0 }}
              animate={{
                rotate: rotation,
                scale: scale,
                opacity: opacity,
                y: -size * 0.25,
              }}
              transition={{
                delay: i * 0.05,
                duration: 0.8,
                type: 'spring',
                stiffness: 100,
              }}
              style={{
                width: petalSize,
                height: petalSize * 1.3,
                background: `radial-gradient(ellipse at center, ${colors.petal} 0%, ${colors.petal}dd 100%)`,
                borderRadius: '50% 50% 50% 50%',
                boxShadow: `0 2px 15px ${colors.petal}66`,
              }}
            />
          ))}

          <motion.div
            className="flower-center"
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.3, type: 'spring', stiffness: 200 }}
            style={{
              width: centerSize,
              height: centerSize,
            }}
          />
        </div>

        <div
          className="stem"
          style={{
            height: stemHeight,
          }}
        >
          <div
            className="leaf leaf-left"
            style={{
              bottom: stemHeight * 0.4,
            }}
          />
          <div
            className="leaf leaf-right"
            style={{
              bottom: stemHeight * 0.6,
            }}
          />
        </div>
      </div>

      <div className="flower-label">
        {member?.name || '成员'}
        <span
          className="emotion-badge"
          style={{ background: colors.petal }}
        >
          {EMOTION_LABELS[emotion] || emotion}
        </span>
      </div>
    </div>
  );
};

export default Flower;
