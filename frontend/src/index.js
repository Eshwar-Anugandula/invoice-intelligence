import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import reportWebVitals from './reportWebVitals';

/**
 * Optimized entry point with React 18 features
 */

const root = ReactDOM.createRoot(document.getElementById('root'));

root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

/**
 * Performance monitoring (optional)
 * Uncomment to enable Web Vitals reporting
 * Learn more: https://bit.ly/CRA-vitals
 */
reportWebVitals();

// Optional: Send to analytics endpoint
// reportWebVitals(console.log);
// reportWebVitals(sendToAnalytics);
