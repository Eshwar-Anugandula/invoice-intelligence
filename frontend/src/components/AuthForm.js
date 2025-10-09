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

  // Sends password reset email
  const handleReset = async (e) => {
    e.preventDefault();
    setError(''); setMessage('');
    setLoading(true);
    const { error: err } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: window.location.origin,
    });
    setLoading(false);
    if (err) return setError(err.message);
    setMessage('Password reset email sent.');
  };

  // Resend confirmation removed per request; rely on Supabase default email flow

  return (
    <div className="auth-wrapper" style={{ background: 'transparent' }}>
      <div className="auth-brand">
        <img src={(process.env.REACT_APP_LOGO_URL?.trim()) || (process.env.PUBLIC_URL + '/logo.jpeg')} alt="Company Logo" className="brand-logo" />
      </div>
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


