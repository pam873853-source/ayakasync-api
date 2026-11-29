CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id bigserial PRIMARY KEY,
    username text NOT NULL,
    email text NOT NULL,
    display_name text,
    password_hash text NOT NULL,
    role text NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin', 'owner')),
    avatar_url text,
    is_active boolean NOT NULL DEFAULT true,
    is_suspended boolean NOT NULL DEFAULT false,
    must_change_password boolean NOT NULL DEFAULT false,
    email_verified_at timestamptz,
    last_login_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT users_username_not_blank CHECK (length(trim(username)) > 0),
    CONSTRAINT users_email_not_blank CHECK (length(trim(email)) > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_lower ON users (lower(username));
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (lower(email));
CREATE INDEX IF NOT EXISTS ix_users_role ON users (role);
CREATE INDEX IF NOT EXISTS ix_users_is_active ON users (is_active);
CREATE INDEX IF NOT EXISTS ix_users_is_suspended ON users (is_suspended);
CREATE INDEX IF NOT EXISTS ix_users_created_at ON users (created_at);

CREATE TABLE IF NOT EXISTS sessions (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_token_hash text NOT NULL UNIQUE,
    csrf_token text NOT NULL,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    ip_address text,
    user_agent text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_sessions_expires_at ON sessions (expires_at);
CREATE INDEX IF NOT EXISTS ix_sessions_revoked_at ON sessions (revoked_at);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    used_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_user_id ON password_reset_tokens (user_id);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_expires_at ON password_reset_tokens (expires_at);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_used_at ON password_reset_tokens (used_at);

CREATE TABLE IF NOT EXISTS api_keys (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name text NOT NULL,
    key_prefix text NOT NULL,
    key_hash text NOT NULL UNIQUE,
    last4 text NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    revoked_at timestamptz,
    expires_at timestamptz,
    last_used_at timestamptz,
    request_count bigint NOT NULL DEFAULT 0,
    max_requests integer,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT api_keys_name_not_blank CHECK (length(trim(name)) > 0)
);

CREATE INDEX IF NOT EXISTS ix_api_keys_user_id ON api_keys (user_id);
CREATE INDEX IF NOT EXISTS ix_api_keys_key_prefix ON api_keys (key_prefix);
CREATE INDEX IF NOT EXISTS ix_api_keys_is_active ON api_keys (is_active);
CREATE INDEX IF NOT EXISTS ix_api_keys_revoked_at ON api_keys (revoked_at);
CREATE INDEX IF NOT EXISTS ix_api_keys_expires_at ON api_keys (expires_at);
CREATE INDEX IF NOT EXISTS ix_api_keys_last_used_at ON api_keys (last_used_at);

CREATE TABLE IF NOT EXISTS plans (
    id bigserial PRIMARY KEY,
    code text NOT NULL UNIQUE,
    name text NOT NULL,
    description text,
    price numeric(12,2) NOT NULL DEFAULT 0,
    currency text NOT NULL DEFAULT 'IDR',
    request_limit integer,
    max_api_keys integer,
    history_limit integer,
    duration_days integer,
    is_active boolean NOT NULL DEFAULT true,
    is_public boolean NOT NULL DEFAULT true,
    features jsonb NOT NULL DEFAULT '[]'::jsonb,
    sort_order integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT plans_code_not_blank CHECK (length(trim(code)) > 0),
    CONSTRAINT plans_name_not_blank CHECK (length(trim(name)) > 0),
    CONSTRAINT plans_price_nonnegative CHECK (price >= 0)
);

CREATE INDEX IF NOT EXISTS ix_plans_is_active ON plans (is_active);
CREATE INDEX IF NOT EXISTS ix_plans_is_public ON plans (is_public);
CREATE INDEX IF NOT EXISTS ix_plans_sort_order ON plans (sort_order);

CREATE TABLE IF NOT EXISTS subscriptions (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id bigint NOT NULL REFERENCES plans(id) ON DELETE RESTRICT,
    status text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'CANCELLED', 'EXPIRED', 'PAST_DUE')),
    starts_at timestamptz NOT NULL DEFAULT now(),
    ends_at timestamptz,
    cancelled_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_subscriptions_user_id ON subscriptions (user_id);
CREATE INDEX IF NOT EXISTS ix_subscriptions_plan_id ON subscriptions (plan_id);
CREATE INDEX IF NOT EXISTS ix_subscriptions_status ON subscriptions (status);
CREATE INDEX IF NOT EXISTS ix_subscriptions_ends_at ON subscriptions (ends_at);

CREATE TABLE IF NOT EXISTS api_endpoints (
    id bigserial PRIMARY KEY,
    slug text NOT NULL UNIQUE,
    name text NOT NULL,
    description text NOT NULL DEFAULT '',
    category text NOT NULL,
    method text NOT NULL CHECK (method IN ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'UPLOAD')),
    path text NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    is_public boolean NOT NULL DEFAULT false,
    requires_api_key boolean NOT NULL DEFAULT true,
    parameters jsonb NOT NULL DEFAULT '[]'::jsonb,
    request_example jsonb NOT NULL DEFAULT '{}'::jsonb,
    response_example jsonb NOT NULL DEFAULT '{}'::jsonb,
    request_limit integer,
    provider text,
    sort_order integer NOT NULL DEFAULT 0,
    created_by bigint REFERENCES users(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT api_endpoints_slug_not_blank CHECK (length(trim(slug)) > 0),
    CONSTRAINT api_endpoints_path_not_blank CHECK (length(trim(path)) > 0)
);

CREATE INDEX IF NOT EXISTS ix_api_endpoints_category ON api_endpoints (category);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_method ON api_endpoints (method);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_is_active ON api_endpoints (is_active);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_is_public ON api_endpoints (is_public);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_requires_api_key ON api_endpoints (requires_api_key);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_path ON api_endpoints (path);
CREATE INDEX IF NOT EXISTS ix_api_endpoints_sort_order ON api_endpoints (sort_order);

CREATE TABLE IF NOT EXISTS api_requests (
    id bigserial PRIMARY KEY,
    user_id bigint REFERENCES users(id) ON DELETE SET NULL,
    api_key_id bigint REFERENCES api_keys(id) ON DELETE SET NULL,
    endpoint_id bigint REFERENCES api_endpoints(id) ON DELETE SET NULL,
    method text NOT NULL,
    path text NOT NULL,
    status_code integer NOT NULL,
    success boolean NOT NULL,
    response_time_ms integer NOT NULL DEFAULT 0,
    request_at timestamptz NOT NULL DEFAULT now(),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_api_requests_user_id ON api_requests (user_id);
CREATE INDEX IF NOT EXISTS ix_api_requests_api_key_id ON api_requests (api_key_id);
CREATE INDEX IF NOT EXISTS ix_api_requests_endpoint_id ON api_requests (endpoint_id);
CREATE INDEX IF NOT EXISTS ix_api_requests_request_at ON api_requests (request_at);
CREATE INDEX IF NOT EXISTS ix_api_requests_success ON api_requests (success);
CREATE INDEX IF NOT EXISTS ix_api_requests_status_code ON api_requests (status_code);

CREATE TABLE IF NOT EXISTS request_logs (
    id bigserial PRIMARY KEY,
    api_request_id bigint REFERENCES api_requests(id) ON DELETE SET NULL,
    user_id bigint REFERENCES users(id) ON DELETE SET NULL,
    api_key_id bigint REFERENCES api_keys(id) ON DELETE SET NULL,
    endpoint_id bigint REFERENCES api_endpoints(id) ON DELETE SET NULL,
    method text NOT NULL,
    path text NOT NULL,
    query_params jsonb NOT NULL DEFAULT '{}'::jsonb,
    request_headers jsonb NOT NULL DEFAULT '{}'::jsonb,
    request_body jsonb,
    ip_address text,
    user_agent text,
    status_code integer NOT NULL,
    error_code text,
    error_message text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_request_logs_api_request_id ON request_logs (api_request_id);
CREATE INDEX IF NOT EXISTS ix_request_logs_user_id ON request_logs (user_id);
CREATE INDEX IF NOT EXISTS ix_request_logs_api_key_id ON request_logs (api_key_id);
CREATE INDEX IF NOT EXISTS ix_request_logs_endpoint_id ON request_logs (endpoint_id);
CREATE INDEX IF NOT EXISTS ix_request_logs_created_at ON request_logs (created_at);
CREATE INDEX IF NOT EXISTS ix_request_logs_status_code ON request_logs (status_code);

CREATE TABLE IF NOT EXISTS payments (
    id bigserial PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id bigint NOT NULL REFERENCES plans(id) ON DELETE RESTRICT,
    order_number text NOT NULL UNIQUE,
    amount numeric(12,2) NOT NULL CHECK (amount >= 0),
    discount_amount numeric(12,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    currency text NOT NULL DEFAULT 'IDR',
    status text NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'WAITING_VERIFICATION', 'APPROVED', 'REJECTED', 'EXPIRED')),
    redeem_code_id bigint,
    provider text NOT NULL DEFAULT 'qr_manual',
    provider_reference text,
    rejection_reason text,
    reviewed_by bigint REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at timestamptz,
    paid_at timestamptz,
    expires_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_payments_user_id ON payments (user_id);
CREATE INDEX IF NOT EXISTS ix_payments_plan_id ON payments (plan_id);
CREATE INDEX IF NOT EXISTS ix_payments_status ON payments (status);
CREATE INDEX IF NOT EXISTS ix_payments_created_at ON payments (created_at);
CREATE INDEX IF NOT EXISTS ix_payments_redeem_code_id ON payments (redeem_code_id);
CREATE INDEX IF NOT EXISTS ix_payments_reviewed_by ON payments (reviewed_by);

CREATE TABLE IF NOT EXISTS payment_proofs (
    id bigserial PRIMARY KEY,
    payment_id bigint NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
    uploaded_by bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    object_key text NOT NULL,
    object_url text,
    content_type text NOT NULL,
    file_size integer NOT NULL CHECK (file_size > 0),
    sha256 text NOT NULL,
    original_filename text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_payment_proofs_payment_id ON payment_proofs (payment_id);
CREATE INDEX IF NOT EXISTS ix_payment_proofs_uploaded_by ON payment_proofs (uploaded_by);
CREATE UNIQUE INDEX IF NOT EXISTS uq_payment_proofs_object_key ON payment_proofs (object_key);

CREATE TABLE IF NOT EXISTS redeem_codes (
    id bigserial PRIMARY KEY,
    code text NOT NULL UNIQUE,
    discount_type text NOT NULL CHECK (discount_type IN ('PERCENTAGE', 'FIXED')),
    discount_value numeric(12,2) NOT NULL CHECK (discount_value >= 0),
    applicable_plans jsonb NOT NULL DEFAULT '[]'::jsonb,
    max_uses integer CHECK (max_uses IS NULL OR max_uses >= 0),
    per_user_limit integer NOT NULL DEFAULT 1 CHECK (per_user_limit >= 0),
    used_count integer NOT NULL DEFAULT 0 CHECK (used_count >= 0),
    expires_at timestamptz,
    is_active boolean NOT NULL DEFAULT true,
    created_by bigint REFERENCES users(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT redeem_codes_code_format CHECK (code ~ '^AYK-[0-9]{6}$'),
    CONSTRAINT redeem_codes_percentage_range CHECK (discount_type <> 'PERCENTAGE' OR discount_value <= 100)
);

CREATE INDEX IF NOT EXISTS ix_redeem_codes_is_active ON redeem_codes (is_active);
CREATE INDEX IF NOT EXISTS ix_redeem_codes_expires_at ON redeem_codes (expires_at);
CREATE INDEX IF NOT EXISTS ix_redeem_codes_created_by ON redeem_codes (created_by);

ALTER TABLE payments DROP CONSTRAINT IF EXISTS payments_redeem_code_id_fkey;
ALTER TABLE payments ADD CONSTRAINT payments_redeem_code_id_fkey FOREIGN KEY (redeem_code_id) REFERENCES redeem_codes(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS redeem_history (
    id bigserial PRIMARY KEY,
    redeem_code_id bigint NOT NULL REFERENCES redeem_codes(id) ON DELETE CASCADE,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payment_id bigint REFERENCES payments(id) ON DELETE SET NULL,
    discount_amount numeric(12,2) NOT NULL CHECK (discount_amount >= 0),
    amount_before numeric(12,2) NOT NULL CHECK (amount_before >= 0),
    amount_after numeric(12,2) NOT NULL CHECK (amount_after >= 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_redeem_history_redeem_code_id ON redeem_history (redeem_code_id);
CREATE INDEX IF NOT EXISTS ix_redeem_history_user_id ON redeem_history (user_id);
CREATE INDEX IF NOT EXISTS ix_redeem_history_payment_id ON redeem_history (payment_id);
CREATE INDEX IF NOT EXISTS ix_redeem_history_created_at ON redeem_history (created_at);

CREATE TABLE IF NOT EXISTS admin_logs (
    id bigserial PRIMARY KEY,
    admin_user_id bigint REFERENCES users(id) ON DELETE SET NULL,
    action text NOT NULL,
    entity_type text NOT NULL,
    entity_id text,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    ip_address text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_admin_logs_admin_user_id ON admin_logs (admin_user_id);
CREATE INDEX IF NOT EXISTS ix_admin_logs_action ON admin_logs (action);
CREATE INDEX IF NOT EXISTS ix_admin_logs_entity_type ON admin_logs (entity_type);
CREATE INDEX IF NOT EXISTS ix_admin_logs_entity_id ON admin_logs (entity_id);
CREATE INDEX IF NOT EXISTS ix_admin_logs_created_at ON admin_logs (created_at);

CREATE TABLE IF NOT EXISTS system_settings (
    id bigserial PRIMARY KEY,
    key text NOT NULL UNIQUE,
    value jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT system_settings_key_not_blank CHECK (length(trim(key)) > 0)
);

CREATE INDEX IF NOT EXISTS ix_system_settings_key ON system_settings (key);

CREATE TABLE IF NOT EXISTS downloader_jobs (
    id bigserial PRIMARY KEY,
    user_id bigint REFERENCES users(id) ON DELETE SET NULL,
    api_key_id bigint REFERENCES api_keys(id) ON DELETE SET NULL,
    endpoint_id bigint REFERENCES api_endpoints(id) ON DELETE SET NULL,
    provider text,
    service text NOT NULL,
    source_url text NOT NULL,
    status text NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    output_object_key text,
    output_url text,
    output_metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    error_code text,
    error_message text,
    file_size bigint,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_downloader_jobs_user_id ON downloader_jobs (user_id);
CREATE INDEX IF NOT EXISTS ix_downloader_jobs_api_key_id ON downloader_jobs (api_key_id);
CREATE INDEX IF NOT EXISTS ix_downloader_jobs_endpoint_id ON downloader_jobs (endpoint_id);
CREATE INDEX IF NOT EXISTS ix_downloader_jobs_status ON downloader_jobs (status);
CREATE INDEX IF NOT EXISTS ix_downloader_jobs_service ON downloader_jobs (service);
CREATE INDEX IF NOT EXISTS ix_downloader_jobs_created_at ON downloader_jobs (created_at);

CREATE TABLE IF NOT EXISTS short_urls (
    id bigserial PRIMARY KEY,
    user_id bigint REFERENCES users(id) ON DELETE SET NULL,
    code text NOT NULL UNIQUE,
    target_url text NOT NULL,
    click_count bigint NOT NULL DEFAULT 0,
    expires_at timestamptz,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT short_urls_code_not_blank CHECK (length(trim(code)) > 0)
);

CREATE INDEX IF NOT EXISTS ix_short_urls_user_id ON short_urls (user_id);
CREATE INDEX IF NOT EXISTS ix_short_urls_code ON short_urls (code);
CREATE INDEX IF NOT EXISTS ix_short_urls_is_active ON short_urls (is_active);
CREATE INDEX IF NOT EXISTS ix_short_urls_expires_at ON short_urls (expires_at);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'users',
        'sessions',
        'password_reset_tokens',
        'api_keys',
        'plans',
        'subscriptions',
        'api_endpoints',
        'api_requests',
        'request_logs',
        'payments',
        'payment_proofs',
        'redeem_codes',
        'redeem_history',
        'admin_logs',
        'system_settings',
        'downloader_jobs',
        'short_urls'
    ]
    LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS trg_%I_updated_at ON %I', table_name, table_name);
        EXECUTE format('CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION set_updated_at()', table_name, table_name);
    END LOOP;
END;
$$;

INSERT INTO plans (code, name, description, price, currency, request_limit, max_api_keys, history_limit, duration_days, is_active, is_public, features, sort_order)
VALUES
    ('free', 'FREE', 'Akses dokumentasi, API Key, dashboard, dan riwayat request dengan batas paket yang dapat diatur admin.', 0, 'IDR', NULL, NULL, NULL, NULL, true, true, '["Akses dokumentasi","API Key","Dashboard pengguna","Riwayat request dengan batas tertentu"]'::jsonb, 1),
    ('pro', 'PRO', 'Semua fitur Free dengan batas request lebih besar dan akses seluruh kategori endpoint yang tersedia.', 10000, 'IDR', NULL, NULL, NULL, NULL, true, true, '["Semua fitur Free","Batas request lebih besar","Akses seluruh kategori endpoint","Riwayat penggunaan lebih lengkap","Prioritas pemrosesan sesuai kapasitas layanan"]'::jsonb, 2),
    ('enterprise', 'INTERPRICE / ENTERPRISE', 'Semua fitur Pro dengan batas penggunaan lebih tinggi, beberapa API Key, statistik lengkap, prioritas layanan, dan dukungan khusus.', 15000, 'IDR', NULL, NULL, NULL, NULL, true, true, '["Semua fitur Pro","Batas penggunaan lebih tinggi","Beberapa API Key","Statistik lebih lengkap","Prioritas layanan","Dukungan khusus"]'::jsonb, 3)
ON CONFLICT (code) DO NOTHING;

INSERT INTO api_endpoints (slug, name, description, category, method, path, is_active, is_public, requires_api_key, parameters, request_example, response_example, request_limit, provider, sort_order)
VALUES
    ('ai-models', 'Daftar Model AI', 'Mengambil daftar model AI yang tersedia dari provider yang dikonfigurasi.', 'AI', 'GET', '/api/ai/models', true, false, true, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{"models":[]}}'::jsonb, NULL, 'AI_API_BASE_URL', 1),
    ('ai-chat', 'AI Chat Multi Provider', 'Mengirim prompt ke penyedia AI yang telah dikonfigurasi.', 'AI', 'POST', '/api/ai/chat', true, false, true, '[{"name":"prompt","in":"body","required":true,"type":"string","description":"Prompt pengguna"},{"name":"model","in":"body","required":false,"type":"string","description":"Model provider"}]'::jsonb, '{"prompt":"Jelaskan cara memakai endpoint ini","model":"optional-model-name"}'::jsonb, '{"status":true,"data":{"reply":"..."}}'::jsonb, NULL, 'AI_API_BASE_URL', 2),
    ('ai-translate', 'Terjemahan AI', 'Menerjemahkan teks ke bahasa target.', 'AI', 'POST', '/api/ai/translate', true, false, true, '[{"name":"text","in":"body","required":true,"type":"string","description":"Teks sumber"},{"name":"target_language","in":"body","required":true,"type":"string","description":"Bahasa target"}]'::jsonb, '{"text":"Hello","target_language":"id"}'::jsonb, '{"status":true,"data":{"translated_text":"Halo"}}'::jsonb, NULL, 'AI_API_BASE_URL', 3),
    ('ai-summarize', 'Ringkasan AI', 'Merangkum teks panjang.', 'AI', 'POST', '/api/ai/summarize', true, false, true, '[{"name":"text","in":"body","required":true,"type":"string","description":"Teks yang akan dirangkum"},{"name":"max_words","in":"body","required":false,"type":"integer","description":"Batas kata"}]'::jsonb, '{"text":"Teks panjang...","max_words":100}'::jsonb, '{"status":true,"data":{"summary":"..."}}'::jsonb, NULL, 'AI_API_BASE_URL', 4),
    ('tiktok-mp3', 'TikTok MP3', 'Memproses audio TikTok yang dapat diakses secara sah melalui provider berizin.', 'TikTok', 'POST', '/api/downloader/tiktok/mp3', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL TikTok yang berhak diproses"}]'::jsonb, '{"url":"https://www.tiktok.com/@username/video/123456"}'::jsonb, '{"status":true,"data":{"job_id":1}}'::jsonb, NULL, 'DOWNLOAD_PROVIDER_BASE_URL', 5),
    ('tiktok-mp4', 'TikTok MP4', 'Memproses video TikTok yang dapat diakses secara sah melalui provider berizin.', 'TikTok', 'POST', '/api/downloader/tiktok/mp4', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL TikTok yang berhak diproses"}]'::jsonb, '{"url":"https://www.tiktok.com/@username/video/123456"}'::jsonb, '{"status":true,"data":{"job_id":1}}'::jsonb, NULL, 'DOWNLOAD_PROVIDER_BASE_URL', 6),
    ('youtube-mp3', 'YouTube MP3', 'Mengambil audio hanya dari sumber yang pengguna berhak unduh atau gunakan.', 'YouTube', 'POST', '/api/downloader/youtube/mp3', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL YouTube yang berhak diproses"}]'::jsonb, '{"url":"YOUR_AUTHORIZED_MEDIA_URL"}'::jsonb, '{"status":true,"data":{"job_id":1}}'::jsonb, NULL, 'DOWNLOAD_PROVIDER_BASE_URL', 7),
    ('youtube-mp4', 'YouTube MP4', 'Memproses video yang pengguna berhak unduh melalui provider berizin.', 'YouTube', 'POST', '/api/downloader/youtube/mp4', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL YouTube yang berhak diproses"}]'::jsonb, '{"url":"YOUR_AUTHORIZED_MEDIA_URL"}'::jsonb, '{"status":true,"data":{"job_id":1}}'::jsonb, NULL, 'DOWNLOAD_PROVIDER_BASE_URL', 8),
    ('instagram', 'Instagram Downloader', 'Memproses media Instagram yang dapat diakses secara sah.', 'Instagram', 'POST', '/api/downloader/instagram', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL Instagram yang berhak diproses"}]'::jsonb, '{"url":"YOUR_AUTHORIZED_MEDIA_URL"}'::jsonb, '{"status":true,"data":{"job_id":1}}'::jsonb, NULL, 'DOWNLOAD_PROVIDER_BASE_URL', 9),
    ('spotify-metadata', 'Spotify Metadata', 'Mengambil metadata lagu, judul, artis, album, dan artwork melalui sumber resmi.', 'Spotify', 'GET', '/api/downloader/spotify', true, false, true, '[{"name":"url","in":"query","required":true,"type":"string","description":"URL Spotify track"}]'::jsonb, '{}'::jsonb, '{"status":true,"data":{"track":{}}}'::jsonb, NULL, 'SPOTIFY_CLIENT_ID', 10),
    ('spotify-preview', 'Spotify Preview', 'Mengambil preview audio apabila tersedia secara resmi.', 'Spotify', 'GET', '/api/downloader/spotify/preview', true, false, true, '[{"name":"url","in":"query","required":true,"type":"string","description":"URL Spotify track"}]'::jsonb, '{}'::jsonb, '{"status":true,"data":{"preview_url":null}}'::jsonb, NULL, 'SPOTIFY_CLIENT_ID', 11),
    ('tools-ping', 'Ping', 'Memeriksa status API.', 'Utilities', 'GET', '/api/tools/ping', true, true, false, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{"message":"pong"}}'::jsonb, NULL, NULL, 12),
    ('tools-info', 'Informasi API', 'Informasi AYAKA SYNC API.', 'Utilities', 'GET', '/api/tools/info', true, true, false, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{}}'::jsonb, NULL, NULL, 13),
    ('tools-shortener', 'URL Shortener', 'Membuat short URL.', 'Utilities', 'POST', '/api/tools/shortener', true, false, true, '[{"name":"url","in":"body","required":true,"type":"string","description":"URL tujuan"}]'::jsonb, '{"url":"https://example.com"}'::jsonb, '{"status":true,"data":{"short_url":"..."}}'::jsonb, NULL, NULL, 14),
    ('tools-qr', 'QR Code Generator', 'Membuat QR Code berdasarkan input pengguna.', 'Utilities', 'GET', '/api/tools/qr', true, false, true, '[{"name":"data","in":"query","required":true,"type":"string","description":"Teks atau URL untuk QR"},{"name":"size","in":"query","required":false,"type":"integer","description":"Ukuran piksel"}]'::jsonb, '{}'::jsonb, '{"status":true,"data":{"format":"png"}}'::jsonb, NULL, NULL, 15),
    ('tools-base64', 'Base64 Encode Decode', 'Encode dan decode Base64.', 'Tools', 'POST', '/api/tools/base64', true, false, true, '[{"name":"text","in":"body","required":true,"type":"string","description":"Teks input"},{"name":"action","in":"body","required":true,"type":"string","description":"encode atau decode"}]'::jsonb, '{"text":"hello","action":"encode"}'::jsonb, '{"status":true,"data":{"result":"aGVsbG8="}}'::jsonb, NULL, NULL, 16),
    ('account-profile', 'Profil Akun', 'Mengambil informasi akun pengguna.', 'Account', 'GET', '/api/account/profile', true, false, true, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{}}'::jsonb, NULL, NULL, 17),
    ('account-usage', 'Penggunaan API Key', 'Melihat penggunaan API Key.', 'Account', 'GET', '/api/account/usage', true, false, true, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{}}'::jsonb, NULL, NULL, 18),
    ('account-history', 'Riwayat Request', 'Melihat riwayat request.', 'Account', 'GET', '/api/account/history', true, false, true, '[{"name":"limit","in":"query","required":false,"type":"integer","description":"Jumlah data"},{"name":"offset","in":"query","required":false,"type":"integer","description":"Offset"}]'::jsonb, '{}'::jsonb, '{"status":true,"data":[]}'::jsonb, NULL, NULL, 19),
    ('system-status', 'Status Sistem', 'Memeriksa status sistem dan layanan.', 'System', 'GET', '/api/system/status', true, true, false, '[]'::jsonb, '{}'::jsonb, '{"status":true,"data":{}}'::jsonb, NULL, NULL, 20)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO system_settings (key, value)
VALUES
    ('app_name', '"AYAKA SYNC API"'::jsonb),
    ('admin_display_name', '"Ayaka Sync"'::jsonb),
    ('owner_name', '"OLPI STORE"'::jsonb),
    ('creator_name', '"ayakaapi"'::jsonb),
    ('base_url', '""'::jsonb),
    ('whatsapp_channel', '"https://whatsapp.com/channel/0029VbEbK4dHgZWWJmXFP52o"'::jsonb),
    ('github_url', '"https://github.com/pam873853-source"'::jsonb),
    ('maintenance_mode', 'false'::jsonb),
    ('api_status', '"operational"'::jsonb),
    ('rate_limit_per_minute', '60'::jsonb),
    ('max_upload_bytes', '5242880'::jsonb)
ON CONFLICT (key) DO NOTHING;
