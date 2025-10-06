import React from 'react';
import './App.css';
import JobsPage from './Pages/JobsPage';

function App() {
  return (
    <div className="App">
      <header className="app-header">
        <h1>Job Board</h1>
        <p>Manage your job listings</p>
      </header>
      <main>
        <JobsPage />
      </main>
    </div>
  );
}

export default App;
