import React, { useState, useEffect } from 'react';
import { addJob, editJob } from '../api';

const JobForm = ({ job, onJobSaved, isEditing = false }) => {
  const [formData, setFormData] = useState({
    title: '',
    company: '',
    description: ''
  });
  const [message, setMessage] = useState({ text: '', type: '' });
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (isEditing && job) {
      setFormData({
        title: job.title || '',
        company: job.company || '',
        description: job.description || ''
      });
    } else {
      setFormData({ title: '', company: '', description: '' });
    }
    setMessage({ text: '', type: '' });
  }, [job, isEditing]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    if (message.text) {
      setMessage({ text: '', type: '' });
    }
  };

  const validateForm = () => {
    if (!formData.title.trim()) {
      setMessage({ text: 'Job title is required.', type: 'error' });
      return false;
    }
    if (!formData.company.trim()) {
      setMessage({ text: 'Company name is required.', type: 'error' });
      return false;
    }
    if (!formData.description.trim()) {
      setMessage({ text: 'Job description is required.', type: 'error' });
      return false;
    }
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }

    setIsSubmitting(true);
    setMessage({ text: '', type: '' });

    try {
      let result;
      if (isEditing) {
        result = await editJob(job.id, formData);
      } else {
        result = await addJob(formData);
      }

      if (result.success) {
        setMessage({ 
          text: isEditing ? 'Job updated successfully!' : 'Job added successfully!', 
          type: 'success' 
        });
        if (!isEditing) {
          setFormData({ title: '', company: '', description: '' });
        }
        onJobSaved(result.data);
      } else {
        setMessage({ text: result.error, type: 'error' });
      }
    } catch (error) {
      setMessage({ text: 'An unexpected error occurred.', type: 'error' });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="job-form">
      <h2 id="job-form-heading">{isEditing ? 'Edit Job' : 'Add New Job'}</h2>
      
      {message.text && (
        <div 
          className={`message ${message.type}`}
          role="alert"
          aria-live="polite"
        >
          {message.text}
        </div>
      )}

      <form onSubmit={handleSubmit} aria-labelledby="job-form-heading">
        <div className="form-group">
          <label htmlFor="title">Job Title *</label>
          <input
            type="text"
            id="title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            placeholder="Enter job title"
            disabled={isSubmitting}
            required
            aria-describedby="title-help"
          />
          <div id="title-help" className="sr-only">
            Enter the title or position name for this job
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="company">Company *</label>
          <input
            type="text"
            id="company"
            name="company"
            value={formData.company}
            onChange={handleChange}
            placeholder="Enter company name"
            disabled={isSubmitting}
            required
            aria-describedby="company-help"
          />
          <div id="company-help" className="sr-only">
            Enter the name of the hiring company or organization
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="description">Description *</label>
          <textarea
            id="description"
            name="description"
            value={formData.description}
            onChange={handleChange}
            placeholder="Enter job description"
            rows="4"
            disabled={isSubmitting}
            required
            aria-describedby="description-help"
          />
          <div id="description-help" className="sr-only">
            Provide details about the job responsibilities and requirements
          </div>
        </div>

        <button 
          type="submit" 
          className="btn btn-primary"
          disabled={isSubmitting}
          aria-describedby="submit-help"
        >
          {isSubmitting 
            ? (isEditing ? 'Updating...' : 'Adding...') 
            : (isEditing ? 'Update Job' : 'Add Job')
          }
        </button>
        <div id="submit-help" className="sr-only">
          {isEditing ? 'Save changes to this job listing' : 'Create a new job listing'}
        </div>
      </form>
    </div>
  );
};

export default JobForm;