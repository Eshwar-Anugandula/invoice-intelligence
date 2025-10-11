import React, { useState } from 'react';
import { supabase } from '../supabaseClient';

export default function AuthForm({ onAuthed }) {
  const [mode, setMode] = useState('signin'); // signin | signup | reset
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Creates a Supabase user; Supabase sends confirmation email if enabled
  const handleSignUp = async (e) => {
    e.preventDefault();
    setError(''); setMessage('');
    if (password !== confirm) {
      setError('Passwords do not match');
      return;
    }
    setLoading(true);
    const { error: err } = await supabase.auth.signUp({ email, password });
    setLoading(false);
    if (err) return setError(err.message);
    setMessage('Check your email to confirm your account.');
    setMode('signin');
  };

  // Signs in with email/password; App listens for session changes
  const handleSignIn = async (e) => {
    e.preventDefault();
    setError(''); setMessage('');
    setLoading(true);
    const { data, error: err } = await supabase.auth.signInWithPassword({ email, password });
    setLoading(false);
    if (err) return setError(err.message);
    onAuthed?.(data.session);
  };

  // Sends password reset email - but first checks if user exists in Supabase
  const handleReset = async (e) => {
    e.preventDefault();
    setError(''); setMessage('');
    setLoading(true);

    try {
      // Step 1: Check if user exists in Supabase auth.users table
      console.log('Checking if user exists in Supabase:', email);
      
      // Call our custom RPC function to check if user exists
      const { data: userExists, error: checkError } = await supabase
        .rpc('check_user_exists', { user_email: email });

      if (checkError) {
        console.error('Error checking user existence:', checkError);
        // If RPC doesn't exist, fall back to sending reset email anyway
        console.log('RPC function not found, proceeding with reset email...');
      } else if (userExists === false) {
        // User does NOT exist in database
        setLoading(false);
        setError('❌ User not found in database. Please sign up first to create an account.');
        console.log('User does not exist in Supabase database');
        return;
      }

      // Step 2: User exists (or we couldn't verify), send reset email
      console.log('✅ User exists in Supabase, sending reset email...');
      const { error: err } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: window.location.origin,
      });
      
      setLoading(false);
      if (err) {
        console.error('Reset email error:', err);
        return setError(err.message);
      }
      
      setMessage('✓ Password reset email sent. Check your inbox!');
      console.log('Password reset email sent successfully');
      
    } catch (err) {
      setLoading(false);
      console.error('Unexpected error during password reset:', err);
      setError('Failed to process password reset. Please try again.');
    }
  };

  // Resend confirmation removed per request; rely on Supabase default email flow

  return (
    <div className="auth-wrapper" style={{ background: 'transparent' }}>
      <a 
        href="https://rekpo.ai/" 
        target="_blank" 
        rel="noopener noreferrer"
        className="auth-brand"
        style={{ textDecoration: 'none' }}
      >
        <img 
          src={(process.env.REACT_APP_LOGO_URL?.trim()) || (process.env.PUBLIC_URL + '/logo.jpeg')} 
          alt="REKPO.AI Logo" 
          className="brand-logo"
          style={{ cursor: 'pointer' }}
        />
      </a>
      <div className="auth-card">
        <div className="auth-header"><span>{mode === 'signin' ? 'Sign in' : mode === 'signup' ? 'Create account' : 'Reset password'}</span></div>
        <form className="auth-body" onSubmit={mode === 'signin' ? handleSignIn : mode === 'signup' ? handleSignUp : handleReset}>
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@company.com" required />
          </div>
          {mode !== 'reset' && (
            <div className="field">
              <label htmlFor="password">Password</label>
              <input id="password" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••" required />
            </div>
          )}
          {mode === 'signup' && (
            <div className="field">
              <label htmlFor="confirm">Confirm password</label>
              <input id="confirm" type="password" value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="••••••••" required />
            </div>
          )}
          {error && <div className="error" role="alert">{error}</div>}
          {message && <div className="hint" role="status">{message}</div>}
          <button className="btn btn-primary btn-block" type="submit" disabled={loading}>{loading ? 'Please wait…' : (mode === 'signin' ? 'Sign in' : mode === 'signup' ? 'Sign up' : 'Send reset email')}</button>
        </form>
        <div className="card-body" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
          {mode !== 'signin' && <button className="btn btn-primary" onClick={() => { setMode('signin'); setError(''); setMessage(''); }}>Have an account? Sign in</button>}
          {mode !== 'signup' && <button className="btn btn-primary" onClick={() => { setMode('signup'); setError(''); setMessage(''); }}>Create account</button>}
          {mode !== 'reset' && <button className="btn btn-primary" onClick={() => { setMode('reset'); setError(''); setMessage(''); }}>Forgot password</button>}
        </div>
      </div>
    </div>
  );
}


