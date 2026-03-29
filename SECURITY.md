# Security Guidelines for AI Code Review Automation

## 🔒 Before Pushing to GitHub

### 1. **NEVER Commit These Files**

Ensure your `.gitignore` includes:
```
.env               # Never commit environment variables
.env.local         # Local configuration
*.key              # Private keys
*.pem              # SSL certificates
credentials.json   # AWS/API credentials
secrets.json       # Any secret files
.aws/              # AWS profiles
```

### 2. **Scan for Secrets**

Before pushing, scan your code for accidental secrets:

```bash
# Install git-secrets (recommended)
git secrets --install

# Scan current repo
git secrets --scan
```

### 3. **Check for Sensitive Data**

Run these commands to find potential issues:

```bash
# Find API keys
grep -r "API_KEY\|api_key\|apiKey" --include="*.py" --include="*.js" src/

# Find hardcoded tokens
grep -r "token\|TOKEN" --include="*.py" --include="*.js" src/

# Find hardcoded passwords
grep -r "password\|PASSWORD" --include="*.py" --include="*.js" src/
```

### 4. **Remove Hardcoded Credentials**

If you find any hardcoded values:
```python
# ❌ BAD
API_KEY = "sk-abc123def456"

# ✅ GOOD
import os
from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv('ANTHROPIC_API_KEY')
```

### 5. **Clean History (If Already Pushed Secrets)**

If secrets were accidentally committed:

```bash
# Remove from git history using BFG
brew install bfg
bfg --delete-files .env

# Or use git-filter-branch
git filter-branch --tree-filter 'rm .env' HEAD

# Force push
git push origin --force-with-lease
```

---

## 🚀 Safe GitHub Export Process

### Step 1: Verify .env File Exists (Local Only)
```bash
# Check .env exists but .env.example is in git
ls -la .env          # Should exist locally
git ls-files | grep .env  # Should NOT show .env
```

### Step 2: Initialize Git Repository
```bash
git init
```

### Step 3: Add All Safe Files
```bash
git add .
```

### Step 4: Verify Nothing Sensitive is Staged
```bash
git diff --cached | grep -i "key\|token\|password\|secret"
# Should return NOTHING
```

### Step 5: Create Initial Commit
```bash
git commit -m "Initial commit: AI Code Review Automation system"
```

### Step 6: Add Remote & Push
```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/ai-code-review-automation.git
git push -u origin main
```

---

## 📋 Files Safe to Commit

### ✅ Include These:
- `src/` - Source code
- `tests/` - Test files
- `docs/` - Documentation
- `config/` - Configuration examples (no secrets)
- `requirements.txt` - Dependencies
- `README.md` - Project documentation
- `.gitignore` - Git ignore rules
- `.env.example` - Template only
- `pyproject.toml` - Project metadata
- `LICENSE` - License file

### ❌ Never Include These:
- `.env` - Real environment variables
- `venv/` or `env/` - Virtual environments
- `__pycache__/` - Python cache
- `.aws/` - AWS credentials
- `*.log` - Log files
- `credentials.json` - API credentials
- Frontend `node_modules/` - Dependencies

---

## 🛡️ Cisco Security Best Practices

### 1. **Repository Visibility**
- Set repository to **Private** (not Public)
- Only share access with authorized team members
- Use GitHub Teams for access control

### 2. **Branch Protection**
```
Settings → Branches → Add Branch Protection Rule
- Require pull request reviews
- Require status checks to pass
- Dismiss stale reviews
```

### 3. **Access Control**
- Add team members individually
- Use role-based permissions (Maintain/Write only)
- Audit access logs regularly

### 4. **Secrets Management**
- Use GitHub Secrets for CI/CD
- Rotate API keys regularly
- Implement key rotation policies

### 5. **Code Review**
- Require peer review before merge
- Use branch protection rules
- Scan dependencies for vulnerabilities

---

## 🔍 Additional Security Checks

### Check 1: Ensure Secrets Not in History
```bash
git log --all --oneline --full-history | wc -l
```

### Check 2: Verify .gitignore Works
```bash
git check-ignore -v .env
# Should output: .env  .gitignore:X
```

### Check 3: See What Would Be Committed
```bash
git status
git diff --cached --name-only
```

---

## 📝 README Update

Add this section to your README:

```markdown
## Security & Credentials

⚠️ **Never commit credentials or secrets to the repository**

1. Copy `.env.example` to `.env`
2. Fill in your actual values
3. `.env` is in `.gitignore` and will not be committed

### Required Environment Variables
- `GITHUB_TOKEN` - GitHub personal access token
- `ANTHROPIC_API_KEY` or AWS Bedrock credentials
- `GITHUB_WEBHOOK_SECRET` - Webhook signing secret

See `.env.example` for all available options.
```

---

## ✅ Final Checklist Before Pushing

- [ ] `.env` file exists locally (not in git)
- [ ] `.env.example` is in repository (templates only)
- [ ] No hardcoded API keys in source code
- [ ] `.gitignore` includes all sensitive paths
- [ ] No private keys, certificates, or credentials
- [ ] No AWS credentials or secrets
- [ ] No personal tokens or passwords
- [ ] Run `git secrets --scan` passes
- [ ] Repository set to Private (if internal)
- [ ] Team members granted appropriate access

---

## 🆘 If Secrets Were Accidentally Pushed

1. **Immediately rotate all exposed credentials**
2. **Remove from git history** (see steps above)
3. **Force push the cleaned repository**
4. **Notify your security team**
5. **Audit for unauthorized access**

---

## References

- [Git Secrets Tool](https://github.com/awslabs/git-secrets)
- [GitHub Security Best Practices](https://docs.github.com/en/code-security)
- [OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [Cisco Security Standards](https://www.cisco.com/site/us/en/about/corporate-responsibility/security.html)
