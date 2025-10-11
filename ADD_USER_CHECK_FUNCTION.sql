-- ============================================================================
-- ADD USER EXISTENCE CHECK FUNCTION
-- ============================================================================
-- Run this in Supabase SQL Editor to add the user check function
-- This will NOT drop or kill your existing database!
-- Safe to run multiple times (uses CREATE OR REPLACE)
-- ============================================================================

-- Create function to check if user exists in auth.users
CREATE OR REPLACE FUNCTION public.check_user_exists(user_email TEXT)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
  -- Check if user with this email exists in auth.users table
  RETURN EXISTS (
    SELECT 1 
    FROM auth.users 
    WHERE email = user_email
  );
END;
$$;

-- Grant execute permission to authenticated and anonymous users
GRANT EXECUTE ON FUNCTION public.check_user_exists(TEXT) TO anon, authenticated;

-- Add helpful comment
COMMENT ON FUNCTION public.check_user_exists IS 'Checks if a user exists in auth.users by email before password reset';

-- Verify the function was created
SELECT 'SUCCESS: check_user_exists function created!' as status;

-- ============================================================================
-- ✅ DONE! 
-- Your existing database is untouched.
-- The new function is ready to use.
-- ============================================================================


