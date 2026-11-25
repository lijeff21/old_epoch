import React from 'react';
import {createRoot} from 'react-dom/client';
import App from './app/App';
import './styles/epoch.css';
import './styles/warm-tape.css';
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
