# 環境變數清單

本檔只列出**需要哪些環境變數**，**不存實際值**。實際值請用：

- 本機開發：`.env` 檔（已加入 `.gitignore`）
- CI/CD：GitHub Actions secrets
- 雲端部署：該平台的 secret manager

## MVP 階段（seo-keyword-research）

### 路徑 A — Ahrefs API v3
| 變數 | 說明 | 如何取得 |
|------|------|----------|
| `AHREFS_API_TOKEN` | API token | Ahrefs 後台 → API → Generate Token（需 Enterprise 方案） |

### 路徑 B — DataForSEO（推薦）
| 變數 | 說明 | 如何取得 |
|------|------|----------|
| `DATAFORSEO_LOGIN` | 登入 email | app.dataforseo.com → API Dashboard |
| `DATAFORSEO_PASSWORD` | API password（非登入密碼） | app.dataforseo.com → API Dashboard |

### 路徑 C — 純 CSV
不需要環境變數，手動匯出 CSV 到 `inputs/`。

---

## 之後階段會用到的

### seo-wordpress-publisher
| 變數 | 說明 | 如何取得 |
|------|------|----------|
| `WP_APP_PASSWORD` | Application Password（**不是**登入密碼） | WordPress 後台 → 使用者 → 個人資料 → Application Passwords |
| `WP_USERNAME` | 發文用的帳號 | 同上 |

### seo-performance-analyzer
| 變數 | 說明 | 如何取得 |
|------|------|----------|
| `GOOGLE_APPLICATION_CREDENTIALS` | Service Account JSON 檔路徑 | GCP Console → IAM → Service Accounts → Keys |
| `GA4_PROPERTY_ID` | GA4 屬性 ID | GA4 後台 → 管理 → 資源詳情 |

> Service Account 要在 GA4「管理 → 資源存取權管理」中加入為 Viewer，
> 同時在 GSC「設定 → 使用者和權限」中加入。

### GitHub 版控
| 變數 | 說明 |
|------|------|
| `GIT_AUTHOR_NAME` | commit author |
| `GIT_AUTHOR_EMAIL` | commit email |
| `GITHUB_TOKEN` | 若要自動 push，用 PAT 或 GH App token |

---

## .env 範例（本機開發）

建立 `.env` 在 repo 根目錄：

```bash
# DataForSEO
DATAFORSEO_LOGIN=your-email@example.com
DATAFORSEO_PASSWORD=your-api-password

# WordPress（第 3 階段）
WP_USERNAME=automation_user
WP_APP_PASSWORD=xxxx xxxx xxxx xxxx xxxx xxxx

# GA4 / GSC（第 4 階段）
GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/sa.json
GA4_PROPERTY_ID=123456789
```

OpenClaw / Claude Code 啟動前用 `source .env` 或搭配 `python-dotenv` 自動載入。
