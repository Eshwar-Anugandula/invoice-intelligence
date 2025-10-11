# Changelog

All notable changes to INVOICE_INTELLIGENCE will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned for v2.0.0
- Vision-based extraction (Gemini/Groq Vision models)
- Multi-method extraction comparison
- Enhanced accuracy with image understanding
- Side-by-side extraction method comparison UI

---

## [1.2.0] - 2024-10-11

### Added
- **Premium UI Effects**: Multi-layered glow animations on auth cards
- **Interactive Logo**: Glowing cyan outline on hover
- **Enhanced Input Fields**: Smooth focus animations with glow effects
- **Password Reset Flow**: Complete password reset functionality with user validation
- **User Validation**: Supabase user existence check before password reset
- **SQL Functions**: ADD_USER_CHECK_FUNCTION for Supabase integration
- **Documentation**: PASSWORD_RESET_GUIDE.md with complete setup instructions
- **Code Quality Report**: CODE_QUALITY_REPORT.md tracking improvements

### Fixed
- **ESLint Warnings**: Resolved no-mixed-operators warnings in ResetPasswordForm
- **Operator Precedence**: Added parentheses for clarity in boolean expressions
- **Code Readability**: Improved error condition checks

### Changed
- **Auth Card Animations**: Now interactive - glow appears on hover/focus
- **Transition Timings**: Optimized for premium feel (0.3-0.5s)
- **Input Focus States**: Enhanced visual feedback with multi-shadow glow
- **UI Color Scheme**: Consistent cyan (#4de1ff) and purple (#7b5cff) accents

### Performance
- **Smooth Animations**: Hardware-accelerated CSS transforms
- **Optimized Transitions**: Efficient box-shadow and border-color animations
- **No Layout Shifts**: Transform-based animations prevent reflows

### Security
- **User Validation**: Check user exists before allowing password reset
- **Supabase Integration**: Secure authentication flow
- **Error Handling**: Comprehensive error messages without data leakage

---

## [1.0.0] - Initial Release

### Features
- AI-Powered invoice extraction using Groq LLM
- Regex-based fallback extraction
- React frontend with modern UI
- Django REST Framework backend
- SQLite database with optimized queries
- File upload with validation
- Caching for performance
- Comprehensive error handling
- Supabase authentication

