import React, { useEffect, useState, useCallback, useMemo } from 'react';
import UploadForm from './components/UploadForm';
import AuthForm from './components/AuthForm';
import ResetPasswordForm from './components/ResetPasswordForm';
import ErrorBoundary from './components/ErrorBoundary';
import { supabase } from './supabaseClient';

/**
 * Optimized App component with proper React hooks and error handling.
 * Improvements:
 * - useCallback for memoized functions
 * - useMemo for computed values
 * - Error boundary for crash protection
 * - Proper cleanup in useEffect
 */
function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [showPasswordReset, setShowPasswordReset] = useState(false);

  // Memoized logo source computation
  const logoSrc = useMemo(() => {
    const envLogo = process.env.REACT_APP_LOGO_URL?.trim();
    return envLogo || `${process.env.PUBLIC_URL}/logo.jpeg`;
  }, []);

  // Check if this is a recovery/reset password flow
  const isRecoveryFlow = useMemo(() => {
    if (typeof window === 'undefined') return false;
    const hash = window.location.hash;
    return hash.includes('type=recovery') || hash.includes('recovery_token');
  }, []);

  // Memoized handler for password reset completion
  const handlePasswordResetComplete = useCallback(() => {
    setShowPasswordReset(false);
    setIsLoggedIn(false);
    // Clear the URL hash
    window.location.hash = '';
  }, []);

  // Memoized logout handler
  const handleLogout = useCallback(async () => {
    try {
      await supabase.auth.signOut();
      setIsLoggedIn(false);
    } catch (error) {
      console.error('Logout failed:', error);
      // Force logout on client side even if API fails
      setIsLoggedIn(false);
    }
  }, []);

  // Memoized login success handler
  const handleAuthSuccess = useCallback(() => {
    setIsLoggedIn(true);
  }, []);

  // Auth state management with Supabase
  useEffect(() => {
    let mounted = true;
    let subscription = null;

    const initAuth = async () => {
      try {
        // If recovery flow, show password reset form
        if (isRecoveryFlow) {
          if (mounted) {
            setShowPasswordReset(true);
            setIsLoggedIn(false);
          }
        } else {
          // Normal flow - sign out
          await supabase.auth.signOut();
          if (mounted) {
            setIsLoggedIn(false);
            setShowPasswordReset(false);
          }
        }

        // Listen to auth state changes
        const { data } = supabase.auth.onAuthStateChange((event, session) => {
          if (!mounted) return;
          
          console.log('Auth state changed:', event, 'Session:', session ? 'exists' : 'none');
          
          // Handle password recovery - FORCE user to reset password
          if (event === 'PASSWORD_RECOVERY' || 
              (session && window.location.hash.includes('type=recovery'))) {
            console.log('🔐 Password recovery mode - showing reset form');
            setShowPasswordReset(true);
            setIsLoggedIn(false);
          } else if (event === 'SIGNED_IN' && !window.location.hash.includes('type=recovery')) {
            // Normal sign in (not from recovery link)
            setIsLoggedIn(!!session);
            setShowPasswordReset(false);
          } else if (event === 'SIGNED_OUT') {
            setIsLoggedIn(false);
            setShowPasswordReset(false);
          }
        });

        subscription = data?.subscription;

      } catch (error) {
        console.error('Auth initialization error:', error);
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    };

    initAuth();

    // Cleanup function
    return () => {
      mounted = false;
      subscription?.unsubscribe?.();
    };
  }, [isRecoveryFlow]);

  // Show loading state during initialization
  if (isLoading) {
    return (
      <div className="App" style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        backgroundColor: '#0f1220'
      }}>
        <div style={{ textAlign: 'center', color: '#fff' }}>
          <div style={{ fontSize: '24px', marginBottom: '10px' }}>⚡</div>
          <div>Loading Invoice Intelligence...</div>
        </div>
      </div>
    );
  }

  return (
    <ErrorBoundary>
      <div className="App">
        {showPasswordReset ? (
          // Show password reset form when user clicks reset link
          <div 
            className="auth-wrapper" 
            style={{
              backgroundImage: `linear-gradient(135deg, rgba(15,18,32,0.8), rgba(20,24,43,0.85)), url(${logoSrc})`,
              backgroundPosition: 'left center',
              backgroundRepeat: 'no-repeat',
              backgroundSize: 'auto 100%'
            }}
          >
            <ResetPasswordForm onPasswordReset={handlePasswordResetComplete} />
          </div>
        ) : !isLoggedIn ? (
          // Show normal login/signup form
          <div 
            className="auth-wrapper" 
            style={{
              backgroundImage: `linear-gradient(135deg, rgba(15,18,32,0.8), rgba(20,24,43,0.85)), url(${logoSrc})`,
              backgroundPosition: 'left center',
              backgroundRepeat: 'no-repeat',
              backgroundSize: 'auto 100%'
            }}
          >
            <AuthForm onAuthed={handleAuthSuccess} />
          </div>
        ) : (
        <div>
          <div className="topbar">
            <a 
              href="https://rekpo.ai/" 
              target="_blank" 
              rel="noopener noreferrer"
              className="logo"
              style={{ textDecoration: 'none', color: 'inherit' }}
            >
              <img 
                src={logoSrc} 
                alt="REKPO.AI Logo" 
                className="brand-logo"
                onError={(e) => {
                  // Fallback if logo fails to load
                  e.target.style.display = 'none';
                }}
              />
            </a>
            <button 
              className="btn btn-logout" 
              onClick={handleLogout}
              aria-label="Logout"
            >
              Log Out
            </button>
          </div>
          <UploadForm />
        </div>
        )}
      </div>
    </ErrorBoundary>
  );
}

export default App;
