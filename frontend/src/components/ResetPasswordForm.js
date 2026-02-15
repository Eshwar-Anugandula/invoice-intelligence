import React, { useState, useEffect } from 'react';
import { supabase } from '../supabaseClient';

/**
 * Password Reset Form - Shows when user clicks reset link from email
 * Allows user to enter new password and confirm it
 */
export default function ResetPasswordForm({ onPasswordReset }) {
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [validatingUser, setValidatingUser] = useState(true);
  const [userValid, setUserValid] = useState(false);

  // Check if user exists in database on mount
  useEffect(() => {
    const checkUser = async () => {
      try {
        // Get session from reset link
        const { data: { session }, error: sessionError } = await supabase.auth.getSession();
        
        if (sessionError) {
          console.error('Session error:', sessionError);
          setError('Invalid password reset link. Please try again.');
          setUserValid(false);
          setValidatingUser(false);
          return;
        }

        if (!session || !session.user) {
          // No session = User doesn't exist in database
          console.log('No user session found - user may not exist in database');
          setError('User not found in database. Please sign up first to create an account.');
          setUserValid(false);
          setValidatingUser(false);
          return;
        }

        // Verify user exists in auth.users table
        const { data: { user }, error: userError } = await supabase.auth.getUser();
        
        if (userError || !user) {
          console.error('User verification error:', userError);
          setError('Your account was not found in our database. Please sign up to create a new account.');
          setUserValid(false);
        } else {
          // ✅ User exists and is verified
          setUserValid(true);
          console.log('✅ User verified in database:', user.email);
          // Don't show message here, just validate silently
        }
      } catch (err) {
        console.error('Error validating user:', err);
        setError('Failed to verify user. Please try again or sign up for a new account.');
        setUserValid(false);
      } finally {
        setValidatingUser(false);
      }
    };

    checkUser();
  }, []);

  const handlePasswordReset = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');

    // Validation
    if (newPassword.length < 6) {
      setError('Password must be at least 6 characters long');
      return;
    }

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setLoading(true);

    try {
      console.log('🔄 Updating password in Supabase...');
      
      // Update password in Supabase (automatically updates database)
      const { data, error: updateError } = await supabase.auth.updateUser({
        password: newPassword
      });

      if (updateError) {
        console.error('❌ Password update error:', updateError);
        throw updateError;
      }

      console.log('✅ Password updated successfully in Supabase!', data);
      setMessage('✓ Password updated successfully! Redirecting to login...');
      
      // Clear the URL hash to prevent re-triggering recovery mode
      window.location.hash = '';
      
      // Sign out and redirect to login after 2 seconds
      setTimeout(async () => {
        console.log('🚪 Signing out and redirecting to login...');
        await supabase.auth.signOut();
        onPasswordReset?.();
      }, 2000);

    } catch (err) {
      console.error('Password reset error:', err);
      setError(err.message || 'Failed to update password. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  // Logo source
  const logoSrc = (process.env.REACT_APP_LOGO_URL?.trim()) || (process.env.PUBLIC_URL + '/logo.jpeg');

  // Show loading while validating user
  if (validatingUser) {
    return (
      <div className="auth-wrapper">
        <a 
          href="https://rekpo.ai/" 
          target="_blank" 
          rel="noopener noreferrer"
          className="auth-brand"
          style={{ textDecoration: 'none' }}
        >
          <img 
            src={logoSrc} 
            alt="REKPO.AI Logo" 
            className="brand-logo"
            style={{ cursor: 'pointer' }}
          />
        </a>
        <div className="auth-card">
          <div className="auth-header">
            <span>Validating Reset Link...</span>
          </div>
          <div className="card-body" style={{ textAlign: 'center', padding: '40px' }}>
            <div style={{ fontSize: '14px', color: '#aeb4c0' }}>
              Please wait while we validate your password reset link...
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Show error if user is not valid
  if (!userValid) {
    const isUserNotFound = (error && error.toLowerCase().includes('not found')) || 
                           (error && error.toLowerCase().includes('please sign up'));
    
    return (
      <div className="auth-wrapper">
        <a 
          href="https://rekpo.ai/" 
          target="_blank" 
          rel="noopener noreferrer"
          className="auth-brand"
          style={{ textDecoration: 'none' }}
        >
          <img 
            src={logoSrc} 
            alt="REKPO.AI Logo" 
            className="brand-logo"
            style={{ cursor: 'pointer' }}
          />
        </a>
        <div className="auth-card">
          <div className="auth-header">
            <span>{isUserNotFound ? 'User Not Found' : 'Invalid Reset Link'}</span>
          </div>
          <div className="card-body">
            <div className="error" style={{ marginBottom: '20px', fontSize: '14px', lineHeight: '1.6' }}>
              {error || 'This password reset link is invalid or has expired.'}
            </div>
            
            {isUserNotFound ? (
              <>
                <button 
                  className="btn btn-primary btn-block" 
                  onClick={onPasswordReset}
                  style={{ marginBottom: '12px' }}
                >
                  Go to Sign Up
                </button>
                <div style={{ textAlign: 'center', fontSize: '13px', color: '#6f7686' }}>
                  Already have an account?{' '}
                  <span 
                    onClick={onPasswordReset}
                    style={{ color: '#4de1ff', cursor: 'pointer', textDecoration: 'underline' }}
                  >
                    Back to Login
                  </span>
                </div>
              </>
            ) : (
              <button 
                className="btn btn-primary btn-block" 
                onClick={onPasswordReset}
              >
                Back to Login
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  // Show password reset form
  return (
    <div className="auth-wrapper">
      <a 
        href="https://rekpo.ai/" 
        target="_blank" 
        rel="noopener noreferrer"
        className="auth-brand"
        style={{ textDecoration: 'none' }}
      >
        <img 
          src={logoSrc} 
          alt="REKPO.AI Logo" 
          className="brand-logo"
          style={{ cursor: 'pointer' }}
        />
      </a>
      <div className="auth-card">
        <div className="auth-header">
          <span>Change Password</span>
        </div>
        <form className="auth-body" onSubmit={handlePasswordReset}>
          <div style={{ marginBottom: '16px', fontSize: '14px', color: '#aeb4c0' }}>
            Please enter your new password below.
          </div>

          <div className="field">
            <label htmlFor="newPassword">New Password</label>
            <input 
              id="newPassword"
              type="password" 
              value={newPassword} 
              onChange={e => setNewPassword(e.target.value)} 
              placeholder="Enter new password"
              minLength={6}
              required 
            />
            <div style={{ fontSize: '12px', color: '#6f7686', marginTop: '4px' }}>
              Minimum 6 characters
            </div>
          </div>

          <div className="field">
            <label htmlFor="confirmPassword">Confirm Password</label>
            <input 
              id="confirmPassword"
              type="password" 
              value={confirmPassword} 
              onChange={e => setConfirmPassword(e.target.value)} 
              placeholder="Confirm new password"
              minLength={6}
              required 
            />
          </div>

          {error && <div className="error" role="alert">{error}</div>}

          <button 
            className="btn btn-primary btn-block" 
            type="submit" 
            disabled={loading || !!message}
          >
            {loading ? 'Updating Password...' : 'Change Password'}
          </button>
          
          {message && (
            <div className="hint" role="status" style={{ color: '#10b981', fontWeight: '600', marginTop: '12px', textAlign: 'center' }}>
              ✓ {message}
            </div>
          )}
        </form>

        <div className="card-body" style={{ textAlign: 'center' }}>
          <button 
            className="btn btn-primary" 
            onClick={onPasswordReset}
            style={{ fontSize: '14px' }}
          >
            Back to Login
          </button>
        </div>
      </div>
    </div>
  );
}

