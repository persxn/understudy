// The first line of defence: whatever goes wrong while the app starts, the page goes on without it.
try { if (window.understudy) require('./main.jsx'); } catch (e) { console.error(e); }
