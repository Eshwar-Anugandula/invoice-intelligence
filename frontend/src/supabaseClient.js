import { createClient } from '@supabase/supabase-js';

// Singleton Supabase client configured from environment variables
const supabaseUrl = process.env.REACT_APP_SUPABASE_URL; // e.g., https://xxx.supabase.co
const supabaseKey = process.env.REACT_APP_SUPABASE_KEY; // anon/public key (dev) or use session for auth

// Only create client if both URL and Key are provided
export const supabase = (supabaseUrl && supabaseKey) 
  ? createClient(supabaseUrl, supabaseKey)
  : null;
