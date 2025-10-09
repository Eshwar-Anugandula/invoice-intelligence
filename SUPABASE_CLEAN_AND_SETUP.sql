-- ============================================================================
-- CLEAN SETUP FOR SUPABASE - Invoice Intelligence
-- ============================================================================
-- Simple script that creates everything fresh
-- Run this in Supabase SQL Editor
-- ============================================================================

-- ============================================================================
-- STEP 1: DROP TABLE (this also removes all policies automatically)
-- ============================================================================

DROP TABLE IF EXISTS public.invoices_extracted CASCADE;

-- ============================================================================
-- STEP 2: CREATE FRESH TABLE
-- ============================================================================

CREATE TABLE public.invoices_extracted (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  invoice_date TEXT,
  invoice_number TEXT,
  amount NUMERIC(12, 2),
  due_date TEXT,
  extraction_method TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- STEP 3: ADD INDEXES (for fast queries)
-- ============================================================================

CREATE INDEX idx_invoices_user_id ON public.invoices_extracted(user_id);
CREATE INDEX idx_invoices_created_at ON public.invoices_extracted(created_at DESC);
CREATE INDEX idx_invoices_invoice_number ON public.invoices_extracted(invoice_number);

-- ============================================================================
-- STEP 4: ENABLE ROW LEVEL SECURITY
-- ============================================================================

ALTER TABLE public.invoices_extracted ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- STEP 5: CREATE SECURITY POLICIES
-- Only authenticated users can access their own data
-- ============================================================================

-- Users can insert their own invoices
CREATE POLICY "authenticated_insert" ON public.invoices_extracted
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

-- Users can view their own invoices
CREATE POLICY "authenticated_select" ON public.invoices_extracted
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

-- Users can update their own invoices
CREATE POLICY "authenticated_update" ON public.invoices_extracted
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

-- Users can delete their own invoices
CREATE POLICY "authenticated_delete" ON public.invoices_extracted
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- STEP 6: AUTO-UPDATE TIMESTAMP TRIGGER
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_invoices_updated_at
    BEFORE UPDATE ON public.invoices_extracted
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- ✅ DONE! Your database is ready.
-- 
-- Next steps:
-- 1. Restart frontend: cd frontend && npm start
-- 2. Login to your app
-- 3. Upload an invoice
-- 4. See "Saved to database" message
-- ============================================================================

-- Verify the setup
SELECT 'SUCCESS: Table created!' as status;

SELECT 
    'Policy: ' || policyname as policies
FROM pg_policies 
WHERE tablename = 'invoices_extracted'
ORDER BY policyname;
