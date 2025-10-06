import React, { useState } from 'react';
import { deleteJob } from '../api';

const JobItem = ({ job, onJobDeleted, onJobEdit }) => {
  const [isDeleting, setIsDeleting] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this job?')) {
      return;
    }

    setIsDeleting(true);
    setMessage({ text: '', type: '' });

    try {
      const result = await deleteJob(job.id);
      
      if (result.success) {
        onJobDeleted(job.id);
      } else {
        setMessage({ text: result.error, type: 'error' });
        setTimeout(() => setMessage({ text: '', type: '' }), 5000);
      }
    } catch (error) {
      setMessage({ text: 'Failed to delete job.', type: 'error' });
      setTimeout(() => setMessage({ text: '', type: '' }), 5000);
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <article className="job-item" aria-labelledby={`job-title-${job.id}`}>
      <div className="job-content">
        <h3 id={`job-title-${job.id}`} className="job-title">{job.title}</h3>
        <p className="job-company" aria-label="Company name">{job.company}</p>
        <p className="job-description" aria-label="Job description">{job.description}</p>
      </div>
      
      {message.text && (
        <div 
          className={`message ${message.type}`}
          role="alert"
          aria-live="polite"
        >
          {message.text}
        </div>
      )}

      <div className="job-actions" role="group" aria-label={`Actions for ${job.title}`}>
        <button 
          onClick={() => onJobEdit(job)}
          className="btn btn-secondary"
          disabled={isDeleting}
          aria-label={`Edit ${job.title} job listing`}
        >
          Edit
        </button>
        <button 
          onClick={handleDelete}
          className="btn btn-danger"
          disabled={isDeleting}
          aria-label={`Delete ${job.title} job listing`}
        >
          {isDeleting ? 'Deleting...' : 'Delete'}
        </button>
      </div>
    </article>
  );
};

export default JobItem;