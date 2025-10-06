import React from 'react';
import JobItem from './JobItem';

const JobList = ({ jobs, loading, error, onJobEdit, onJobDeleted, onRetry }) => {

  if (loading) {
    return (
      <div className="loading" role="status" aria-live="polite">
        <div className="spinner" aria-hidden="true"></div>
        <span>Loading jobs...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="job-list">
        <div className="error-message" role="alert" aria-live="assertive">
          {error}
        </div>
        <button onClick={onRetry} className="btn btn-primary">
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="job-list">
      <h2 id="jobs-list-heading">Job Listings ({jobs?.length || 0})</h2>
      
      {!jobs || jobs.length === 0 ? (
        <p className="no-jobs" role="status">
          No jobs available. Add your first job above!
        </p>
      ) : (
        <ul className="jobs-container" aria-labelledby="jobs-list-heading">
          {jobs.map(job => (
            <li key={job.id}>
              <JobItem
                job={job}
                onJobDeleted={onJobDeleted}
                onJobEdit={onJobEdit}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default JobList;