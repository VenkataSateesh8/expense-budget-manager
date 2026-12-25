-- Expense & Budget Management System schema (MySQL 8.0.16+)

CREATE TABLE IF NOT EXISTS categories (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name        VARCHAR(60)  NOT NULL,
    type        ENUM('income', 'expense') NOT NULL,
    is_default  BOOLEAN      NOT NULL DEFAULT FALSE,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_categories_type_name (type, name),
    UNIQUE KEY uq_categories_id_type (id, type),
    CONSTRAINT chk_categories_name CHECK (CHAR_LENGTH(TRIM(name)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS transactions (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    category_id     INT UNSIGNED    NOT NULL,
    type            ENUM('income', 'expense') NOT NULL,
    amount          DECIMAL(12, 2)  NOT NULL,
    txn_date        DATE            NOT NULL,
    description     VARCHAR(255)    NOT NULL DEFAULT '',
    payment_method  VARCHAR(30)     NOT NULL,
    created_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_transactions_date (txn_date, id),
    KEY idx_transactions_type_date (type, txn_date),
    KEY idx_transactions_category_date (category_id, txn_date),
    CONSTRAINT fk_transactions_category FOREIGN KEY (category_id, type)
        REFERENCES categories (id, type),
    CONSTRAINT chk_transactions_amount CHECK (amount > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS budgets (
    id             INT UNSIGNED   NOT NULL AUTO_INCREMENT,
    month          DATE           NOT NULL,
    category_id    INT UNSIGNED   NULL,
    category_type  ENUM('income', 'expense') NOT NULL DEFAULT 'expense',
    amount         DECIMAL(12, 2) NOT NULL,
    -- NULL category_id means the overall budget. scope_key turns that NULL
    -- into 0 so the unique key also blocks duplicate overall budgets.
    scope_key      INT UNSIGNED   GENERATED ALWAYS AS (IFNULL(category_id, 0)) VIRTUAL,
    created_at     TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_budgets_month_scope (month, scope_key),
    CONSTRAINT fk_budgets_category FOREIGN KEY (category_id, category_type)
        REFERENCES categories (id, type),
    CONSTRAINT chk_budgets_amount CHECK (amount > 0),
    CONSTRAINT chk_budgets_month CHECK (DAYOFMONTH(month) = 1),
    CONSTRAINT chk_budgets_type CHECK (category_type = 'expense')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
