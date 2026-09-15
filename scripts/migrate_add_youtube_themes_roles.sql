-- ============================================
-- MIGRACIÓN: Construcción Temática + Clasificación de Roles (WP-1 Sección 3.2.3 y 3.2.4)
-- ============================================

-- Temas inducidos por dimensión, con sus quotes de soporte y videos de origen
CREATE TABLE IF NOT EXISTS youtube_themes (
    id SERIAL PRIMARY KEY,
    dimension VARCHAR(30) NOT NULL,
    theme_label TEXT NOT NULL,
    verbatim_quotes TEXT[],
    video_ids TEXT[] NOT NULL,
    reviewed BOOLEAN DEFAULT FALSE,  -- curaduría humana (temas inducidos por LLM requieren revisión)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_yt_themes_dimension ON youtube_themes(dimension);

-- Roles asignados a entidades, con evidencia y justificación
CREATE TABLE IF NOT EXISTS youtube_entity_roles (
    id SERIAL PRIMARY KEY,
    entity_name TEXT NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN (
        'ARCHITECT', 'OPERATOR', 'TARGET', 'RECRUITER', 'ENABLER', 'SUPPORT', 'ENFORCER'
    )),
    video_ids TEXT[] NOT NULL,
    justification TEXT,
    reviewed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(entity_name, role)
);

CREATE INDEX IF NOT EXISTS idx_yt_entity_roles_entity ON youtube_entity_roles(entity_name);
CREATE INDEX IF NOT EXISTS idx_yt_entity_roles_role ON youtube_entity_roles(role);

COMMENT ON TABLE youtube_themes IS 'Temas inducidos por LLM a partir de extracciones dimensionales agregadas (WP-1 3.2.3)';
COMMENT ON TABLE youtube_entity_roles IS 'Roles asignados a entidades según la taxonomía fija del WP-1 (Tabla 2.7)';
COMMENT ON COLUMN youtube_themes.reviewed IS 'Los temas inducidos por LLM casi siempre requieren curaduría humana antes de reportarse';
