-- migrate:up
INSERT INTO segment (segment_code, description) VALUES
    ('RES',      'Residential'),
    ('SML_COMM', 'Small commercial')
ON CONFLICT (segment_code) DO NOTHING;

-- migrate:down
DELETE FROM segment WHERE segment_code IN ('RES','SML_COMM');
