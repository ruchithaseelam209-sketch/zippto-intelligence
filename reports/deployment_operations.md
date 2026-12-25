# Zippto Deployment Operations

## 1. Deployment Architecture

Zippto uses Streamlit Community Cloud to host its interactive analytics dashboard.

The application uses:
- Public GitHub repository for application source code.
- Private GitHub repository for operational datasets.
- Streamlit Cloud Secrets for authentication.
- Python, Pandas, NumPy, Plotly and Streamlit.

## 2. Private Dataset Connection

- Repository: `ruchithaseelam209-sketch/zippto-private-data`
- Branch: `main`
- Dataset: `orders_clean.csv`

Operational data is stored separately from the public application repository.

## 3. Streamlit Secrets Configuration

The following configuration keys are required:

```toml
GITHUB_TOKEN = "YOUR_READ_ONLY_TOKEN"
GITHUB_REPOSITORY = "ruchithaseelam209-sketch/zippto-private-data"
GITHUB_BRANCH = "main"
```

Security requirements:
- Never commit access tokens to Git.
- Never include credentials in source code or reports.
- Restrict token access to the required private repository.
- Grant Contents read-only permission.
- Regenerate exposed or compromised credentials.

## 4. Authentication Recovery - December 25, 2026

The deployed dashboard encountered a GitHub authentication failure while retrieving its private operational dataset.

Recovery procedure:
1. Regenerate the existing fine-grained GitHub token.
2. Verify access to the private data repository.
3. Update GITHUB_TOKEN in Streamlit Cloud Secrets.
4. Preserve the repository and branch configuration.
5. Save the updated secrets.
6. Reload the deployed dashboard.

Result: The deployed dashboard loaded successfully and private operational data access was restored.

## 5. Deployment Verification

Recommended checks:
- Confirm the dashboard opens without login.
- Verify private dataset retrieval.
- Check dashboard sections and visualizations.
- Test operational filters.
- Review application logs if data retrieval fails.

## 6. Maintenance

- Keep operational datasets in the private repository.
- Store credentials exclusively in Streamlit Cloud Secrets.
- Exclude recovery backups and diagnostic logs from commits.
- Review staged changes before committing.
- Verify the live deployment after significant code changes.
