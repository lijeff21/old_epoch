import React from 'react';
import {createRoot} from 'react-dom/client';
import StudioPage from './features/studio/pages/StudioPage';
import './styles/epoch.css';
createRoot(document.getElementById('root')!).render(<React.StrictMode><StudioPage/></React.StrictMode>);
