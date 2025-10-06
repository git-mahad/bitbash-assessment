import React, { useState, useEffect } from 'react';
import { getJobs } from '../api';
import JobForm from '../Components/JobForm';
import JobList from '../Components/JobList';
import FilterSort from '../Components/FilterSort';

const JobsPage = () => {
  const [editingJob, setEditingJob] = useState(null);
  const [allJobs, setAllJobs] = useState([]);
  const [filteredJobs, setFilteredJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchJobs = async () => {
    setLoading(true);
    setError('');

    try {
      const result = await getJobs();
      
      if (result.success) {
        setAllJobs(result.data);
        setFilteredJobs(result.data);
      } else {
        setError(result.error);
      }
    } catch (error) {
      setError('Failed to load jobs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleJobSaved = (savedJob) => {
    fetchJobs();
    if (editingJob) {
      setEditingJob(null);
    }
  };

  const handleJobEdit = (job) => {
    setEditingJob(job);
  };

  const handleCancelEdit = () => {
    setEditingJob(null);
  };

  const handleJobDeleted = (jobId) => {
    const updatedJobs = allJobs.filter(job => job.id !== jobId);
    setAllJobs(updatedJobs);
    setFilteredJobs(updatedJobs);
  };

  const handleFilteredJobsChange = (filtered) => {
    setFilteredJobs(filtered);
  };

  return (
    <div className="jobs-page">
      <section aria-labelledby="job-form-heading">
        <JobForm 
          job={editingJob}
          onJobSaved={handleJobSaved}
          isEditing={!!editingJob}
        />
        
        {editingJob && (
          <div className="edit-mode" role="status" aria-live="polite">
            <p>Editing: <strong>{editingJob.title}</strong></p>
            <button onClick={handleCancelEdit} className="btn btn-secondary">
              Cancel Edit
            </button>
          </div>
        )}
      </section>

      <section aria-labelledby="jobs-list-heading">
        <FilterSort 
          jobs={allJobs}
          onFilteredJobsChange={handleFilteredJobsChange}
        />

        <JobList 
          jobs={filteredJobs}
          loading={loading}
          error={error}
          onJobEdit={handleJobEdit}
          onJobDeleted={handleJobDeleted}
          onRetry={fetchJobs}
        />
      </section>
    </div>
  );
};

export default JobsPage;