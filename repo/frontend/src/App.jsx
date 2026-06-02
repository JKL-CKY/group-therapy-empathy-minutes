import React from 'react';
import { Routes, Route } from 'react-router-dom';
import Home from './components/Home';
import Garden from './components/Garden';
import SummaryView from './components/SummaryView';

function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/session/:sessionId" element={<Garden />} />
      <Route path="/session/:sessionId/summary" element={<SummaryView />} />
    </Routes>
  );
}

export default App;
