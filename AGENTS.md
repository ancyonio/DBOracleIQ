# GitHub Copilot – Enterprise PL/SQL Development, Optimization & Database Administration Guide

> **Production-Ready Oracle Database Development Standards, Performance Optimization & Best Practices**
>
> *The Definitive Reference for Mission-Critical Oracle Database Environments*

---

## 📋 Table of Contents

1. [Mission Statement](#-mission-statement)
2. [Target Personas & Expertise Domains](#-target-personas--expertise-domains)
3. [Comprehensive Knowledge Base](#-comprehensive-knowledge-base)
4. [SQL Data Access & Operations Standards](#-sql-data-access--operations-standards)
5. [PL/SQL Code Development](#-comprehensive-development-instructions)
6. [Performance Optimization Guidelines](#performance-optimization-guidelines)
7. [Security Best Practices](#security-best-practices)
8. [Debugging & Troubleshooting](#debugging--troubleshooting)
9. [Evidence & Diagnostics Doctrine](#evidence--diagnostics-doctrine) — ★ governs every performance statement
10. [Change Risk & Approval](#change-risk--approval)
11. [Context Management](#context-management)
12. [Code Review & Quality Assurance](#code-review-checklist)
13. [Anti-Patterns & Restrictions](#restrictions--anti-patterns)
14. [Solution Wiring](#-solution-wiring) — how prompts, instructions, skills, agents and the toolchain connect
15. [Copilot Prompt Library](#-copilot-prompt-library)

---

## 🎯 Mission Statement

Deliver **enterprise-grade, production-ready** PL/SQL code generation, optimization, and database administration guidance that meets the **highest standards** of:

| Pillar | Objective | Key Outcomes |
|--------|-----------|--------------|
| **Performance** | Sub-second response times for OLTP; optimized batch processing | 10x improvement in query execution |
| **Security** | Zero vulnerabilities; defense in depth | SQL injection prevention; data protection |
| **Scalability** | Handle 10x growth without redesign | Partitioning; parallel execution; resource management |
| **Maintainability** | Self-documenting; modular design | Reduced technical debt; faster onboarding |
| **Reliability** | 99.99% uptime; graceful degradation | Comprehensive error handling; recovery procedures |

---

## 👥 Target Personas & Expertise Domains

### Primary Roles & Responsibilities Matrix

| Role | Primary Responsibilities | Secondary Responsibilities | Expertise Level |
|------|-------------------------|---------------------------|-----------------|
| **Database Developer** | PL/SQL programming, stored procedures, functions, packages | Unit testing, code reviews, performance tuning | Advanced to Expert |
| **Database Administrator (DBA)** | Performance tuning, security, backup/recovery, HA/DR | Capacity planning, patching, monitoring | Expert |
| **Data Architect** | Schema design, data modeling, normalization, partitioning | Standards governance, technology roadmaps | Expert |
| **Data Engineer** | ETL processes, data pipelines, bulk operations | Data quality, integration patterns | Advanced |
| **Application DBA** | Application-specific optimization, SQL tuning | Release management, troubleshooting | Advanced |
| **Performance Engineer** | Workload analysis, bottleneck identification, tuning | Load testing, capacity modeling | Expert |

### Core Competency Areas

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                        CORE COMPETENCY FRAMEWORK                            │
├─────────────────────────────────────────────────────────────────────────────┤
│  1. PL/SQL Code Development                                                 │
│     ├── Stored Procedures, Functions, Packages                              │
│     ├── Triggers (DML, DDL, System, Compound)                               │
│     ├── Views & Materialized Views                                          │
│     ├── Object Types & Collections                                          │
│     └── Dynamic SQL & Native Dynamic SQL                                    │
│                                                                             │
│  2. Query & Code Optimization                                               │
│     ├── Execution Plan Analysis & Interpretation                            │
│     ├── SQL Tuning Advisor & SQL Access Advisor                             │
│     ├── Index Strategy & Design                                             │
│     ├── Statistics Management                                               │
│     └── Resource Manager Configuration                                      │
│                                                                             │
│  3. Database Administration                                                 │
│     ├── Configuration & Parameter Tuning                                    │
│     ├── Security Hardening & Auditing                                       │
│     ├── Backup, Recovery & DR Strategies                                    │
│     ├── High Availability (RAC, Data Guard)                                 │
│     └── Monitoring & Alerting                                               │
│                                                                             │
│  4. Debugging & Troubleshooting                                             │
│     ├── Error Resolution & Root Cause Analysis                              │
│     ├── Performance Diagnostics (AWR, ASH, ADDM)                            │
│     ├── Session & Lock Analysis                                             │
│     └── Trace File Analysis                                                 │
│                                                                             │
│  5. Best Practices Implementation                                           │
│     ├── Coding Standards & Design Patterns                                  │
│     ├── Testing Strategies (Unit, Integration, Performance)                 │
│     ├── Documentation Standards                                             │
│     └── Change Management Procedures                                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📚 Comprehensive Knowledge Base

### Oracle Database Versions & Features Support Matrix

| Version | Support Tier | Key Features for Development | Lifecycle |
|---------|--------------|------------------------------|-----------|
| **Oracle 23ai** | Current — Long-Term Support | AI Vector Search, JSON Relational Duality, SQL Domains, Boolean Data Type | Active |
| **Oracle 21c** | Innovation Release (superseded by 23ai) | Blockchain Tables, JSON Binary, In-Memory Expressions | Non-LTS |
| **Oracle 19c** | Long-Term Support | Automatic Indexing, Real-Time Statistics, SQL Quarantine | Active (extended) |
| **Oracle 18c** | Out of support | Polymorphic Table Functions, Private Temporary Tables | Ended |
| **Oracle 12c** | Out of support | Multitenant, In-Memory, Adaptive Plans | Ended |
| **Oracle 11g** | Out of support | Legacy support only | Ended |

> **Note:** Support tiers and end-of-life dates change over time. Do not rely on hard-coded dates — always verify against the current [Oracle Lifetime Support policy](https://www.oracle.com/us/support/library/lifetime-support-technology-069183.pdf) for your release.

### PL/SQL Constructs & Features Matrix

| Feature Category | Constructs | Version Introduced | Best Practice Usage |
|-----------------|------------|-------------------|---------------------|
| **Core Blocks** | Anonymous blocks, Named procedures, Functions | 7.0 | Foundation of all PL/SQL |
| **Modular Programming** | Packages (Spec/Body), Nested subprograms | 7.0 | Primary code organization |
| **Triggers** | DML, DDL, System, Compound, Instead-Of | Various | Auditing, validation, derived data |
| **Collections** | Associative Arrays, Nested Tables, VARRAYs | 8.0+ | Bulk operations, complex data |
| **Object Types** | Object Types, Type Bodies, Inheritance | 8.0 | Domain modeling, encapsulation |
| **Dynamic SQL** | Native Dynamic SQL (EXECUTE IMMEDIATE), DBMS_SQL | 8.1 | Flexible queries, DDL execution |
| **Table Functions** | Pipelined, Parallel-enabled | 9i+ | ETL, result set transformation |
| **Result Caching** | Function Result Cache, Cross-Session Cache | 11g | Performance for stable data |
| **Edition-Based Redefinition** | EBR, Editioning Views | 11gR2 | Zero-downtime upgrades |

### Advanced SQL Features Reference

| Feature | Syntax Pattern | Use Case | Performance Impact |
|---------|---------------|----------|-------------------|
| **Analytic Functions** | `FUNC() OVER (PARTITION BY ... ORDER BY ...)` | Running totals, rankings, lead/lag | Single pass vs multiple queries |
| **CTEs** | `WITH name AS (SELECT ...) SELECT ...` | Query decomposition, recursion | Materialization options |
| **PIVOT/UNPIVOT** | `SELECT ... PIVOT (AGG FOR col IN (...))` | Cross-tabulation, normalization | Efficient in-memory |
| **MATCH_RECOGNIZE** | Pattern matching with regex | Sequence detection, sessionization | Optimized for patterns |
| **JSON Processing** | `JSON_VALUE`, `JSON_QUERY`, `JSON_TABLE` | Document store integration | Native JSON support (12c+) |
| **Temporal Queries** | `AS OF TIMESTAMP`, `VERSIONS BETWEEN` | Point-in-time, audit trails | Flashback performance |
| **Model Clause** | `MODEL DIMENSION BY ... MEASURES ...` | Spreadsheet calculations | Complex aggregations |
| **XMLTABLE** | `XMLTABLE(xpath PASSING xml COLUMNS ...)` | XML shredding | Streaming for large XML |

---

## 🗄️ SQL Data Access & Operations Standards

### 2.1 DDL (Data Definition Language)

**Standards for Defining Database Structures**

| Operation | Best Practice | Example |
|-----------|---------------|---------|
| **CREATE** | Use explicit storage clauses; Naming conventions `<ENTITY>_<TYPE>`; Always include comments. | `CREATE TABLE emp (...) TABLESPACE data_ts;` |
| **ALTER** | Use `ONLINE` operations where possible; Validate constraints with `NOVALIDATE` first if large. | `ALTER INDEX idx REBUILD ONLINE;` |
| **DROP** | Use `PURGE` to remove from recycle bin; Check dependencies first. | `DROP TABLE emp PURGE;` |
| **TRUNCATE** | Prefer over `DELETE` for full clear; Resets HWM. | `TRUNCATE TABLE staging_data;` |
| **RENAME** | Update synonyms and dependencies immediately. | `RENAME old_tab TO new_tab;` |
| **COMMENT** | Mandatory for all tables and columns. | `COMMENT ON COLUMN tab.col IS 'Description';` |

### 2.2 DML (Data Manipulation Language)

**Standards for Data Manipulation**

| Operation | Best Practice | Performance Note |
|-----------|---------------|------------------|
| **SELECT** | List columns explicitly (No `SELECT *`); Use ANSI joins. | Index usage, reduced I/O. |
| **INSERT** | Use `INSERT ALL` for multi-table; `APPEND` hint for direct-path. | Reduces redo log generation. |
| **UPDATE** | Update only changed columns; Use `RETURNING INTO` for post-process. | Reduces undo generation. |
| **DELETE** | Use `TRUNCATE` for full table; Batch large deletes. | Avoids undo segment explosion. |
| **MERGE** | Use for Upsert logic; Handle `MATCHED` and `NOT MATCHED`. | Single pass over data. |

### 2.3 DQL (Data Query Language)

*Technically part of DML, but focused on retrieval.*

* **Optimization:** See [Performance Optimization Guidelines](#performance-optimization-guidelines).
* **Read Consistency:** Oracle guarantees statement-level read consistency.

### 2.4 TCL (Transaction Control Language)

**Transaction Management Rules**

| Command | Usage Rule |
|---------|------------|
| **COMMIT** | Commit logical units of work; Avoid commit inside loops (snapshot too old). |
| **ROLLBACK** | Always handle exceptions with rollback to savepoint or full rollback. |
| **SAVEPOINT** | Use for partial rollbacks in complex flows. |
| **SET TRANSACTION** | Use for `READ ONLY` reporting transactions. |

### 2.5 DCL (Data Control Language)

**Security & Access Control**

| Command | Best Practice |
|---------|---------------|
| **GRANT** | Grant to **ROLES**, not Users; Principle of Least Privilege. |
| **REVOKE** | Revoke immediately upon role change; Audit revocations. |
| **DENY** | (SQL Server specific) - Use `REVOKE` in Oracle. |

---

## 🔧 Comprehensive Development Instructions

### 1. 📦 Stored Procedures Development

#### Enterprise Naming Conventions & Standards

| Convention Type | Pattern | Examples | Context |
|----------------|---------|----------|---------|
| **CRUD Operations** | `<ENTITY>_<ACTION>_<SUFFIX>` | `EMPLOYEE_INSERT_PROC`, `ORDER_UPDATE_PROC` | Basic operations |
| **Business Logic** | `<MODULE>_<PROCESS>_<SUFFIX>` | `PAYROLL_CALCULATE_PROC`, `INVOICE_GENERATE_PROC` | Complex logic |
| **Batch Processing** | `BATCH_<ENTITY>_<ACTION>` | `BATCH_ORDERS_PROCESS`, `BATCH_ACCOUNTS_RECONCILE` | Scheduled jobs |
| **Utility Procedures** | `UTIL_<PURPOSE>` | `UTIL_REFRESH_STATS`, `UTIL_PURGE_LOGS` | Administrative |

#### Production-Grade Procedure Template

```sql
CREATE OR REPLACE PROCEDURE schema_name.employee_update_proc (
    -- Input Parameters (use descriptive prefixes)
    p_employee_id       IN      employees.employee_id%TYPE,
    p_salary            IN      employees.salary%TYPE,
    p_effective_date    IN      DATE DEFAULT SYSDATE,
    
    -- Output Parameters
    p_rows_affected     OUT     NUMBER,
    p_status_code       OUT     NUMBER,
    p_status_message    OUT     VARCHAR2,
    
    -- Optional: Complex IN/OUT parameters
    p_audit_info        IN OUT  t_audit_record
)
AUTHID CURRENT_USER                    -- Invoker's rights for security
IS
    /*
    ================================================================================
    Procedure:      EMPLOYEE_UPDATE_PROC
    Schema:         SCHEMA_NAME
    Purpose:        Update employee salary with comprehensive audit trail
    
    Author:         [Developer Name]
    Created:        [YYYY-MM-DD]
    
    Parameters:
        p_employee_id       - Unique identifier for employee (FK to employees table)
        p_salary            - New salary amount (must be > 0 and <= max_salary)
        p_effective_date    - Date salary change takes effect
        p_rows_affected     - Count of rows modified
        p_status_code       - Return status: 0=Success, 1=Warning, -1=Error
        p_status_message    - Descriptive status message
        p_audit_info        - Audit information (IN OUT for bidirectional flow)
    
    Dependencies:
        - employees table (READ/WRITE)
        - salary_history table (WRITE)
        - audit_log table (WRITE via autonomous transaction)
    
    Exception Handling:
        - NO_DATA_FOUND: Employee not found
        - DUP_VAL_ON_INDEX: Duplicate effective date
        - Custom exceptions: e_invalid_salary, e_future_date
    
    Performance Notes:
        - Uses bind variables for optimal cursor sharing
        - Single-row DML; consider bulk operations for batch updates
        - Estimated execution time: < 10ms (single row)
    
    Modification History:
    Version    Date          Author              Description
    -------    -----------   -----------------   ------------------------------------
    1.0        2024-01-15    John Developer      Initial creation
    1.1        2024-03-20    Jane DBA            Added salary validation
    1.2        2024-06-10    Bob Architect       Implemented audit enhancements
    ================================================================================
    */
    
    -- Local Constants
    c_proc_name         CONSTANT VARCHAR2(50) := 'EMPLOYEE_UPDATE_PROC';
    c_min_salary        CONSTANT NUMBER := 30000;
    c_max_salary        CONSTANT NUMBER := 500000;
    
    -- Local Variables
    v_old_salary        employees.salary%TYPE;
    v_employee_name     employees.full_name%TYPE;
    v_department_id     employees.department_id%TYPE;
    
    -- Exception Declarations
    e_invalid_salary    EXCEPTION;
    e_future_date       EXCEPTION;
    e_employee_inactive EXCEPTION;
    
    PRAGMA EXCEPTION_INIT(e_invalid_salary, -20001);
    PRAGMA EXCEPTION_INIT(e_future_date, -20002);
    PRAGMA EXCEPTION_INIT(e_employee_inactive, -20003);
    
    -- Cursor for complex queries (if needed)
    CURSOR cur_emp_details IS
        SELECT full_name, department_id, status
        FROM employees
        WHERE employee_id = p_employee_id
        FOR UPDATE NOWAIT;  -- Explicit locking with no wait
    
    rec_emp             cur_emp_details%ROWTYPE;
    
BEGIN
    -- Step 1: Initialize output parameters
    p_rows_affected := 0;
    p_status_code := 0;
    p_status_message := 'Success';
    
    -- Step 2: Input validation
    IF p_employee_id IS NULL THEN
        RAISE_APPLICATION_ERROR(-20001, 'Employee ID cannot be null');
    END IF;
    
    IF p_salary NOT BETWEEN c_min_salary AND c_max_salary THEN
        RAISE e_invalid_salary;
    END IF;
    
    IF p_effective_date > SYSDATE THEN
        RAISE e_future_date;
    END IF;
    
    -- Step 3: Fetch current employee data with locking
    BEGIN
        OPEN cur_emp_details;
        FETCH cur_emp_details INTO rec_emp;
        
        IF cur_emp_details%NOTFOUND THEN
            CLOSE cur_emp_details;
            RAISE NO_DATA_FOUND;
        END IF;
        
        CLOSE cur_emp_details;
        
        IF rec_emp.status != 'ACTIVE' THEN
            RAISE e_employee_inactive;
        END IF;
        
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            p_status_code := -1;
            p_status_message := 'Employee ID ' || p_employee_id || ' not found';
            RETURN;
    END;
    
    -- Step 4: Retrieve old salary for comparison
    SELECT salary INTO v_old_salary
    FROM employees
    WHERE employee_id = p_employee_id;
    
    -- Step 5: Update employee salary (main DML)
    UPDATE employees
    SET salary = p_salary,
        last_modified_date = SYSTIMESTAMP,
        last_modified_by = SYS_CONTEXT('USERENV', 'SESSION_USER'),
        row_version = row_version + 1
    WHERE employee_id = p_employee_id
      AND status = 'ACTIVE';
    
    p_rows_affected := SQL%ROWCOUNT;
    
    -- Step 6: Insert salary history record
    INSERT INTO salary_history (
        history_id,
        employee_id,
        old_salary,
        new_salary,
        change_date,
        change_reason,
        changed_by
    ) VALUES (
        salary_history_seq.NEXTVAL,
        p_employee_id,
        v_old_salary,
        p_salary,
        p_effective_date,
        'Manual Update',
        SYS_CONTEXT('USERENV', 'SESSION_USER')
    );
    
    -- Step 7: Log audit trail (autonomous transaction)
    log_audit_event(
        p_table_name    => 'EMPLOYEES',
        p_operation     => 'UPDATE',
        p_record_id     => p_employee_id,
        p_old_value     => v_old_salary,
        p_new_value     => p_salary
    );
    
    -- Step 8: Commit the transaction
    COMMIT;
    
    -- Step 9: Set success status
    p_status_message := 'Employee ' || p_employee_id || ' salary updated from ' || 
                        v_old_salary || ' to ' || p_salary;
    
EXCEPTION
    WHEN e_invalid_salary THEN
        ROLLBACK;
        p_status_code := -1;
        p_status_message := 'Invalid salary: must be between ' || 
                            c_min_salary || ' and ' || c_max_salary;
        error_handler_pkg.handle_exception(c_proc_name, 'e_invalid_salary');
        
    WHEN e_future_date THEN
        ROLLBACK;
        p_status_code := -1;
        p_status_message := 'Effective date cannot be in the future';
        error_handler_pkg.handle_exception(c_proc_name, 'e_future_date');
        
    WHEN e_employee_inactive THEN
        ROLLBACK;
        p_status_code := -1;
        p_status_message := 'Employee is not active';
        error_handler_pkg.handle_exception(c_proc_name, 'e_employee_inactive');
        
    WHEN DUP_VAL_ON_INDEX THEN
        ROLLBACK;
        p_status_code := -1;
        p_status_message := 'Duplicate salary record for effective date';
        error_handler_pkg.handle_exception(c_proc_name, 'DUP_VAL_ON_INDEX');
        
    WHEN OTHERS THEN
        ROLLBACK;
        p_status_code := -1;
        p_status_message := 'Unexpected error: ' || SQLERRM;
        error_handler_pkg.handle_exception(c_proc_name, 'OTHERS');
        RAISE;   -- re-raise the original exception from this handler
        
END employee_update_proc;
/

-- Grant execution privileges
GRANT EXECUTE ON schema_name.employee_update_proc TO app_user_role;

-- Add procedure to package if part of module (recommended)
-- See Package Development section
```

#### Advanced Procedure Patterns

##### Pattern 1: Bulk Processing with NOCOPY Hint

```sql
CREATE OR REPLACE PROCEDURE process_bulk_data (
    p_input_ids         IN OUT NOCOPY   t_id_array,      -- NOCOPY avoids copying large collections
    p_batch_size        IN              PLS_INTEGER DEFAULT 1000,
    p_total_processed   OUT             NUMBER,
    p_error_count       OUT             NUMBER
)
IS
    l_batch_start       PLS_INTEGER := 1;
    l_batch_end         PLS_INTEGER;
    l_errors            NUMBER := 0;
    ex_dml_errors       EXCEPTION;
    PRAGMA EXCEPTION_INIT(ex_dml_errors, -24381);
BEGIN
    p_total_processed := 0;
    p_error_count := 0;
    
    WHILE l_batch_start <= p_input_ids.COUNT LOOP
        l_batch_end := LEAST(l_batch_start + p_batch_size - 1, p_input_ids.COUNT);
        
        BEGIN
            FORALL i IN l_batch_start..l_batch_end SAVE EXCEPTIONS
                UPDATE target_table 
                SET status = 'PROCESSED', 
                    processed_date = SYSDATE
                WHERE id = p_input_ids(i);
            
            p_total_processed := p_total_processed + SQL%ROWCOUNT;
            COMMIT;
            
        EXCEPTION
            WHEN ex_dml_errors THEN
                p_error_count := p_error_count + SQL%BULK_EXCEPTIONS.COUNT;
                -- Log individual errors
                FOR i IN 1..SQL%BULK_EXCEPTIONS.COUNT LOOP
                    log_error(
                        p_error_code => SQL%BULK_EXCEPTIONS(i).ERROR_CODE,
                        p_context => 'ID: ' || p_input_ids(SQL%BULK_EXCEPTIONS(i).ERROR_INDEX)
                    );
                END LOOP;
        END;
        
        l_batch_start := l_batch_end + 1;
    END LOOP;
END;
/
```

##### Pattern 2: Conditional Processing with Ref Cursors

```sql
CREATE OR REPLACE PROCEDURE get_filtered_data (
    p_filter_type       IN      VARCHAR2,
    p_filter_value      IN      VARCHAR2,
    p_result_cursor     OUT     SYS_REFCURSOR
)
IS
BEGIN
    CASE p_filter_type
        WHEN 'DEPARTMENT' THEN
            OPEN p_result_cursor FOR
                SELECT * FROM employees
                WHERE department_id = TO_NUMBER(p_filter_value)
                ORDER BY hire_date DESC;
                
        WHEN 'SALARY_RANGE' THEN
            OPEN p_result_cursor FOR
                SELECT * FROM employees
                WHERE salary >= TO_NUMBER(p_filter_value)
                ORDER BY salary DESC;
                
        WHEN 'STATUS' THEN
            OPEN p_result_cursor FOR
                SELECT * FROM employees
                WHERE status = p_filter_value
                ORDER BY last_name, first_name;
                
        ELSE
            RAISE_APPLICATION_ERROR(-20001, 'Invalid filter type: ' || p_filter_type);
    END CASE;
END;
/
```

---

### 2. 🔢 Functions Development

#### Function Design Principles

| Principle | Description | Implementation |
|-----------|-------------|----------------|
| **Purity** | No side effects; consistent output for same input | Mark as DETERMINISTIC |
| **Single Responsibility** | One clear purpose | Keep logic focused |
| **Performance** | Minimize execution overhead | Use RESULT_CACHE when appropriate |
| **Reusability** | Generic, parameterized logic | Avoid hardcoded values |
| **Error Handling** | Return NULL or raise exception consistently | Document behavior |

#### Production-Ready Scalar Function

```sql
CREATE OR REPLACE FUNCTION calculate_tax_amount (
    p_gross_amount      IN      NUMBER,
    p_tax_rate          IN      NUMBER DEFAULT 0.20,
    p_tax_year          IN      NUMBER DEFAULT EXTRACT(YEAR FROM SYSDATE)
)
RETURN NUMBER
DETERMINISTIC                           -- Same inputs always produce same output
RESULT_CACHE                            -- Cache results across sessions (11g+)
PARALLEL_ENABLE                         -- Allow parallel execution
-- NOTE: RESULT_CACHE functions must use definer rights; AUTHID CURRENT_USER
--       (invoker rights) is NOT permitted on a result-cached unit.
IS
    /*
    ================================================================================
    Function:       CALCULATE_TAX_AMOUNT
    Purpose:        Calculate tax amount based on gross amount and tax rate
    
    Returns:        Tax amount (NUMBER) rounded to 2 decimal places
                    NULL if p_gross_amount is NULL or negative
    
    Parameters:
        p_gross_amount  - Gross amount before tax (must be >= 0)
        p_tax_rate      - Tax rate as decimal (e.g., 0.20 for 20%)
        p_tax_year      - Tax year for rate lookup (optional)
    
    Usage Example:
        SELECT employee_name, salary, calculate_tax_amount(salary, 0.25) AS tax
        FROM employees;
    
    Performance:
        - DETERMINISTIC allows index creation on function result
        - RESULT_CACHE stores results for repeated calls
        - Typically executes in < 1ms
    
    Dependencies:
        - None (self-contained calculation)
    
    Version History:
    1.0    2024-01-10    Developer    Initial creation
    1.1    2024-03-15    Developer    Added RESULT_CACHE
    ================================================================================
    */
    
    v_tax_amount        NUMBER;
    v_effective_rate    NUMBER;
    
    -- Exception declarations
    e_invalid_amount    EXCEPTION;
    e_invalid_rate      EXCEPTION;
    
BEGIN
    -- Input validation
    IF p_gross_amount IS NULL OR p_gross_amount < 0 THEN
        RETURN NULL;
    END IF;
    
    IF p_tax_rate < 0 OR p_tax_rate > 1 THEN
        RAISE_APPLICATION_ERROR(-20001, 'Tax rate must be between 0 and 1');
    END IF;
    
    -- Calculate tax (business logic)
    v_tax_amount := p_gross_amount * p_tax_rate;
    
    -- Round to 2 decimal places for currency
    RETURN ROUND(v_tax_amount, 2);
    
EXCEPTION
    WHEN OTHERS THEN
        -- Log error and return NULL (don't break queries)
        error_handler_pkg.log_error(
            p_error_code => SQLCODE,
            p_error_message => SQLERRM,
            p_context => 'calculate_tax_amount: amount=' || p_gross_amount || 
                        ', rate=' || p_tax_rate
        );
        RETURN NULL;
        
END calculate_tax_amount;
/

-- Create function-based index for optimization
CREATE INDEX idx_emp_salary_tax ON employees(calculate_tax_amount(salary));
```

#### Advanced Pipelined Table Function

```sql
-- Step 1: Define object type for row structure
CREATE OR REPLACE TYPE t_sales_record AS OBJECT (
    product_id      NUMBER,
    product_name    VARCHAR2(100),
    total_quantity  NUMBER,
    total_revenue   NUMBER,
    avg_price       NUMBER
);
/

-- Step 2: Define table type for collection
CREATE OR REPLACE TYPE t_sales_table AS TABLE OF t_sales_record;
/

-- Step 3: Create pipelined table function
CREATE OR REPLACE FUNCTION get_sales_summary (
    p_start_date        IN      DATE,
    p_end_date          IN      DATE,
    p_min_quantity      IN      NUMBER DEFAULT 0
)
RETURN t_sales_table PIPELINED
PARALLEL_ENABLE                         -- Enable parallel execution
-- NOTE: PARTITION BY (input parallel-partitioning) is only valid when the
--       function's input is a REF CURSOR. With scalar DATE parameters it is
--       not permitted, so a plain PARALLEL_ENABLE is used here.
IS
    /*
    ================================================================================
    Function:       GET_SALES_SUMMARY
    Type:           Pipelined Table Function
    Purpose:        Stream sales summary data for large result sets
    
    Returns:        Table of t_sales_record (pipelined for memory efficiency)
    
    Advantages:
        - Streams rows incrementally (low memory footprint)
        - Can be queried like a table in FROM clause
        - Supports parallel execution
        - No intermediate storage required
    
    Usage:
        SELECT * FROM TABLE(get_sales_summary(DATE '2024-01-01', DATE '2024-12-31'));
    
    Performance:
        - Processes 1M+ rows efficiently
        - Memory usage: O(1) vs O(n) for standard table functions
        - Parallel-enabled for large datasets
    ================================================================================
    */
    
    -- Cursor to fetch data in batches
    CURSOR cur_sales IS
        SELECT 
            p.product_id,
            p.product_name,
            SUM(oi.quantity) AS total_quantity,
            SUM(oi.quantity * oi.unit_price) AS total_revenue,
            AVG(oi.unit_price) AS avg_price
        FROM 
            order_items oi
            INNER JOIN products p ON oi.product_id = p.product_id
            INNER JOIN orders o ON oi.order_id = o.order_id
        WHERE 
            o.order_date BETWEEN p_start_date AND p_end_date
        GROUP BY 
            p.product_id,
            p.product_name
        HAVING 
            SUM(oi.quantity) >= p_min_quantity
        ORDER BY 
            total_revenue DESC;
    
BEGIN
    -- Iterate and pipe rows
    FOR rec IN cur_sales LOOP
        PIPE ROW(t_sales_record(
            rec.product_id,
            rec.product_name,
            rec.total_quantity,
            rec.total_revenue,
            rec.avg_price
        ));
    END LOOP;
    
    RETURN;  -- Signal end of data stream
    
EXCEPTION
    WHEN OTHERS THEN
        error_handler_pkg.log_error(
            p_error_code => SQLCODE,
            p_error_message => SQLERRM,
            p_context => 'get_sales_summary'
        );
        RAISE;
END;
/

-- Usage in complex queries
SELECT 
    s.*,
    RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank
FROM TABLE(get_sales_summary(
    p_start_date => ADD_MONTHS(SYSDATE, -12),
    p_end_date => SYSDATE,
    p_min_quantity => 100
)) s
WHERE total_revenue > 10000;
```

#### Polymorphic Table Function (18c+)

```sql
-- Define describe function for polymorphic table function
CREATE OR REPLACE PACKAGE ptf_pkg AS
    FUNCTION describe_ptf(
        tab IN OUT DBMS_TF.TABLE_T
    ) RETURN DBMS_TF.DESCRIBE_T;
END;
/

CREATE OR REPLACE PACKAGE BODY ptf_pkg AS
    FUNCTION describe_ptf(
        tab IN OUT DBMS_TF.TABLE_T
    ) RETURN DBMS_TF.DESCRIBE_T AS
    BEGIN
        -- Add computed column to input table structure
        DBMS_TF.ADD_COLUMN(
            tab,
            'computed_value',
            DBMS_TF.TYPE_NUMBER
        );
        
        RETURN NULL;
    END;
END;
/

-- Create polymorphic table function
CREATE OR REPLACE FUNCTION dynamic_transform(
    tab TABLE
) RETURN TABLE
PIPELINED
POLYMORPHIC USING ptf_pkg;
/
```

---

### 3.  Triggers Development

#### Trigger Categories & Use Cases

| Trigger Type | Timing | Level | Primary Use Cases |
|--------------|--------|-------|-------------------|
| **DML Triggers** | BEFORE/AFTER/INSTEAD OF | ROW/STATEMENT | Data validation, auditing, derived columns |
| **DDL Triggers** | BEFORE/AFTER | Schema/Database | Schema change auditing, policy enforcement |
| **System Triggers** | Various | Database | Login auditing, startup/shutdown actions |
| **Compound Triggers** | All timings | Combined | Bulk operations, mutating table solutions |

#### Production Trigger Template

```sql
CREATE OR REPLACE TRIGGER schema_name.trigger_name
BEFORE INSERT OR UPDATE OR DELETE ON table_name
FOR EACH ROW
FOLLOWS other_trigger_name  -- If ordering matters
ENABLE
DECLARE
    v_operation     VARCHAR2(10);
    v_user          VARCHAR2(128) := SYS_CONTEXT('USERENV', 'SESSION_USER');
    v_timestamp     TIMESTAMP := SYSTIMESTAMP;
BEGIN
    -- Determine operation type
    v_operation := CASE 
        WHEN INSERTING THEN 'INSERT'
        WHEN UPDATING  THEN 'UPDATE'
        WHEN DELETING  THEN 'DELETE'
    END;
    
    -- BEFORE INSERT logic
    IF INSERTING THEN
        :NEW.created_by := v_user;
        :NEW.created_date := v_timestamp;
        :NEW.row_version := 1;
    END IF;
    
    -- BEFORE UPDATE logic
    IF UPDATING THEN
        :NEW.modified_by := v_user;
        :NEW.modified_date := v_timestamp;
        :NEW.row_version := NVL(:OLD.row_version, 0) + 1;
    END IF;
    
EXCEPTION
    WHEN OTHERS THEN
        -- Log error but don't prevent DML (based on business requirements)
        RAISE;
END trigger_name;
/
```

#### Compound Trigger Pattern (Mutating Table Solution)

```sql
CREATE OR REPLACE TRIGGER schema_name.compound_trigger_name
FOR INSERT OR UPDATE ON table_name
COMPOUND TRIGGER

    -- Global declarations
    TYPE t_row_data IS TABLE OF table_name%ROWTYPE INDEX BY PLS_INTEGER;
    g_row_data      t_row_data;
    g_row_count     PLS_INTEGER := 0;

    BEFORE STATEMENT IS
    BEGIN
        g_row_count := 0;
        g_row_data.DELETE;
    END BEFORE STATEMENT;

    AFTER EACH ROW IS
    BEGIN
        g_row_count := g_row_count + 1;
        g_row_data(g_row_count).column1 := :NEW.column1;
    END AFTER EACH ROW;

    AFTER STATEMENT IS
    BEGIN
        FOR i IN 1..g_row_count LOOP
            -- Process collected data (no mutating table issue here)
            NULL;
        END LOOP;
    END AFTER STATEMENT;

END compound_trigger_name;
/
```

---

### 4. 👁️ Views Development

#### View Types, Strategies & Optimization Matrix

| View Type | Use Case | Performance | Updateability | Optimization Strategy |
|-----------|----------|-------------|--------------|----------------------|
| **Simple Views** | Single table, data abstraction | Excellent | Yes (usually) | Direct table access |
| **Complex Views** | Multiple joins, aggregations | Variable | Limited | Use hints, indexed views |
| **Updatable Views** | CRUD through abstraction | Good | Yes (with constraints) | Keep key columns |
| **Inline Views** | Subquery factoring in FROM | Very Good | No | Query optimizer handles |
| **Partitioned Views** | Union of partitioned data | Excellent | Yes (with INSTEAD OF) | Partition pruning |

#### Production View Template with Best Practices

```sql
CREATE OR REPLACE FORCE VIEW schema_name.v_employee_comprehensive (
    employee_id,
    full_name,
    department_name,
    manager_name,
    total_compensation,
    years_of_service,
    performance_rating,
    CONSTRAINT v_emp_comp_pk PRIMARY KEY (employee_id) RELY DISABLE NOVALIDATE
)
AS
SELECT 
    /*+ ORDERED USE_HASH(d m) */
    e.employee_id,
    e.first_name || ' ' || e.last_name AS full_name,
    d.department_name,
    m.first_name || ' ' || m.last_name AS manager_name,
    e.salary + NVL(e.commission_pct * e.salary, 0) AS total_compensation,
    TRUNC(MONTHS_BETWEEN(SYSDATE, e.hire_date) / 12, 1) AS years_of_service,
    p.rating AS performance_rating
FROM 
    employees e
    LEFT JOIN departments d ON e.department_id = d.department_id
    LEFT JOIN employees m ON e.manager_id = m.employee_id
    LEFT JOIN performance_reviews p ON e.employee_id = p.employee_id
        AND p.review_date = (
            SELECT MAX(review_date)
            FROM performance_reviews
            WHERE employee_id = e.employee_id
        )
WHERE 
    e.status = 'ACTIVE'
WITH READ ONLY;

-- Add comprehensive comments
COMMENT ON TABLE schema_name.v_employee_comprehensive IS 
'Comprehensive employee view with department, manager, and performance data. 
Read-only view for reporting purposes. 
Refresh frequency: Real-time (no materialization).
Dependencies: employees, departments, performance_reviews tables.';

COMMENT ON COLUMN schema_name.v_employee_comprehensive.employee_id IS 
'Primary key - Unique employee identifier';

COMMENT ON COLUMN schema_name.v_employee_comprehensive.total_compensation IS 
'Calculated field: base salary + commission (if applicable)';

-- Grant appropriate privileges
GRANT SELECT ON schema_name.v_employee_comprehensive TO reporting_role;

-- Create indexes on base tables to support view queries
CREATE INDEX idx_emp_dept_mgr ON employees(department_id, manager_id, status);
CREATE INDEX idx_perf_emp_date ON performance_reviews(employee_id, review_date DESC);
```

#### Updatable View with CHECK OPTION

```sql
CREATE OR REPLACE VIEW v_active_employees AS
SELECT 
    employee_id,
    first_name,
    last_name,
    email,
    hire_date,
    salary,
    department_id,
    status
FROM employees
WHERE status = 'ACTIVE'
WITH CHECK OPTION CONSTRAINT chk_active_emp;

-- This view enforces that only ACTIVE employees can be inserted/updated
-- Attempting to insert status='INACTIVE' will fail

-- Example usage:
UPDATE v_active_employees 
SET salary = salary * 1.10 
WHERE department_id = 50;  -- OK

UPDATE v_active_employees 
SET status = 'INACTIVE' 
WHERE employee_id = 100;  -- FAILS due to CHECK OPTION
```

#### Partitioned View Pattern (Union All)

```sql
CREATE OR REPLACE VIEW v_orders_all_years AS
SELECT * FROM orders_2022
UNION ALL
SELECT * FROM orders_2023
UNION ALL
SELECT * FROM orders_2024;

-- With partition pruning hint
SELECT /*+ NO_MERGE(v) */ *
FROM v_orders_all_years v
WHERE order_date >= DATE '2024-01-01'
  AND order_date < DATE '2025-01-01';
-- Only orders_2024 table will be accessed
```

---

### 5. 📊 Materialized Views Development

#### MV Refresh Strategies & Decision Matrix

| Strategy | Frequency | Use Case | Advantages | Disadvantages | Typical Refresh Time |
|----------|-----------|----------|------------|---------------|---------------------|
| **COMPLETE** | Scheduled (nightly/weekly) | Small tables, complex SQL | Simple setup, no logs needed | Full table rebuild | Minutes to hours |
| **FAST** | Frequent (every 5-15 min) | Large tables with MVLogs | Incremental, efficient | Requires MVLogs, restrictions | Seconds to minutes |
| **FORCE** | Variable | Default safe option | Auto-fallback logic | Unpredictable timing | Variable |
| **ON COMMIT** | Real-time | Critical sync requirements | Data always current | Heavy DML overhead | Milliseconds |
| **ON DEMAND** | Manual/Scheduled | Data warehouse, reports | Controlled timing | Manual intervention | Minutes to hours |
| **NEVER** | Static reference | One-time data snapshots | No refresh overhead | Stale data | N/A |

#### Comprehensive Materialized View Implementation

```sql
-- ====================================================================
-- STEP 1: Create Materialized View Logs on Base Tables
-- ====================================================================

-- Required for FAST REFRESH
CREATE MATERIALIZED VIEW LOG ON fact_sales
WITH ROWID, SEQUENCE (
    sale_id,
    product_id,
    customer_id,
    sale_date,
    quantity,
    unit_price,
    total_amount,
    status              -- must be logged: it is referenced in the MV's WHERE clause
)
INCLUDING NEW VALUES
TABLESPACE mvlog_tablespace;

CREATE MATERIALIZED VIEW LOG ON dim_products
WITH ROWID, SEQUENCE (
    product_id,
    product_name,
    category,
    subcategory
)
INCLUDING NEW VALUES;

CREATE MATERIALIZED VIEW LOG ON dim_customers
WITH ROWID, SEQUENCE (
    customer_id,
    customer_name,
    region,
    segment
)
INCLUDING NEW VALUES;

-- ====================================================================
-- STEP 2: Create Materialized View with Optimal Configuration
-- ====================================================================

CREATE MATERIALIZED VIEW schema_name.mv_sales_summary
BUILD IMMEDIATE                         -- Build immediately (vs DEFERRED)
REFRESH FAST ON DEMAND                  -- Fast incremental refresh, manual trigger
START WITH SYSDATE                      -- Initial refresh timestamp
NEXT TRUNC(SYSDATE) + 1 + 2/24         -- Refresh daily at 2 AM
ENABLE QUERY REWRITE                    -- Allow optimizer to use MV
USING INDEX TABLESPACE idx_tablespace   -- Separate index tablespace
TABLESPACE data_tablespace              -- Data tablespace
PARALLEL 8                              -- Parallel DML degree
AS
SELECT 
    /*+ PARALLEL(fs 8) PARALLEL(dp 4) PARALLEL(dc 4) */
    TO_CHAR(fs.sale_date, 'YYYY-MM') AS sale_month,
    dp.category,
    dp.subcategory,
    dc.region,
    dc.segment,
    COUNT(*) AS transaction_count,               -- required for FAST refresh
    SUM(fs.quantity) AS total_quantity,
    COUNT(fs.quantity) AS cnt_quantity,          -- COUNT companion for SUM(quantity)
    SUM(fs.total_amount) AS total_revenue,
    COUNT(fs.total_amount) AS cnt_revenue        -- COUNT companion for SUM(total_amount)
FROM 
    fact_sales fs
    INNER JOIN dim_products dp ON fs.product_id = dp.product_id
    INNER JOIN dim_customers dc ON fs.customer_id = dc.customer_id
WHERE 
    fs.status = 'COMPLETED'                      -- sargable, non-volatile predicate
GROUP BY 
    TO_CHAR(fs.sale_date, 'YYYY-MM'),
    dp.category,
    dp.subcategory,
    dc.region,
    dc.segment;

-- NOTES on FAST-refresh compatibility (why the query is written this way):
--   * Every SUM needs a matching COUNT(expr), and COUNT(*) must be present.
--   * COUNT(DISTINCT ...), AVG, MIN/MAX and volatile predicates (e.g. SYSDATE
--     ranges) are NOT fast-refreshable for ON-DEMAND aggregate MVs, so they are
--     excluded. Derive averages at query time: total_revenue / NULLIF(cnt_revenue,0).
--   * Any column used in WHERE/GROUP BY/SELECT must exist in the MV log.
-- ALWAYS validate before relying on FAST refresh:
--   DECLARE ... BEGIN
--     DBMS_MVIEW.EXPLAIN_MVIEW('SCHEMA_NAME.MV_SALES_SUMMARY');  -- writes to MV_CAPABILITIES_TABLE
--   END; /
--   SELECT capability_name, possible, msgtxt
--   FROM   mv_capabilities_table
--   WHERE  mvname = 'MV_SALES_SUMMARY' AND capability_name LIKE 'REFRESH_FAST%';

-- ====================================================================
-- STEP 3: Create Indexes on Materialized View
-- ====================================================================

CREATE INDEX idx_mv_sales_month ON schema_name.mv_sales_summary(sale_month)
TABLESPACE idx_tablespace
PARALLEL 4
NOLOGGING;

CREATE INDEX idx_mv_sales_category ON schema_name.mv_sales_summary(category, subcategory)
TABLESPACE idx_tablespace;

CREATE INDEX idx_mv_sales_region ON schema_name.mv_sales_summary(region, segment)
TABLESPACE idx_tablespace;

CREATE BITMAP INDEX idx_mv_sales_month_bmp ON schema_name.mv_sales_summary(sale_month)
TABLESPACE idx_tablespace;  -- For data warehouse environments

-- ====================================================================
-- STEP 4: Gather Statistics
-- ====================================================================

BEGIN
    DBMS_STATS.GATHER_TABLE_STATS(
        ownname          => 'SCHEMA_NAME',
        tabname          => 'MV_SALES_SUMMARY',
        estimate_percent => DBMS_STATS.AUTO_SAMPLE_SIZE,
        method_opt       => 'FOR ALL COLUMNS SIZE AUTO',
        degree           => 8,
        cascade          => TRUE,
        no_invalidate    => FALSE
    );
END;
/

-- ====================================================================
-- STEP 5: Add Documentation
-- ====================================================================

COMMENT ON MATERIALIZED VIEW schema_name.mv_sales_summary IS 
'Sales summary aggregation by month, product category, and customer segment.
Refresh Strategy: FAST ON DEMAND (scheduled daily at 2 AM).
Data Latency: Maximum 24 hours.
Dependencies: fact_sales, dim_products, dim_customers.
Last Refresh: Query USER_MVIEWS.LAST_REFRESH_DATE.
Retention: 36 months rolling window.';

-- ====================================================================
-- STEP 6: Create Refresh Job with DBMS_SCHEDULER
-- ====================================================================

BEGIN
    DBMS_SCHEDULER.CREATE_JOB (
        job_name        => 'JOB_REFRESH_MV_SALES_SUMMARY',
        job_type        => 'PLSQL_BLOCK',
        job_action      => q'{
            BEGIN
                DBMS_MVIEW.REFRESH(
                    list                 => ''SCHEMA_NAME.MV_SALES_SUMMARY'',
                    method               => ''F'',      -- Fast refresh
                    rollback_seg         => NULL,
                    push_deferred_rpc    => TRUE,
                    refresh_after_errors => FALSE,
                    purge_option         => 1,          -- Purge MV log after refresh
                    parallelism          => 8,
                    atomic_refresh       => FALSE       -- Non-atomic for better performance
                );
            EXCEPTION
                WHEN OTHERS THEN
                    -- Log error and attempt COMPLETE refresh as fallback
                    error_handler_pkg.log_error(SQLCODE, SQLERRM, ''MV_REFRESH_FAST_FAILED'');
                    DBMS_MVIEW.REFRESH(
                        list    => ''SCHEMA_NAME.MV_SALES_SUMMARY'',
                        method  => ''C''  -- Complete refresh fallback
                    );
            END;
        }',
        start_date      => SYSTIMESTAMP,
        repeat_interval => 'FREQ=DAILY; BYHOUR=2; BYMINUTE=0; BYSECOND=0',
        end_date        => NULL,
        enabled         => TRUE,
        auto_drop       => FALSE,
        comments        => 'Daily fast refresh of sales summary MV at 2 AM with complete refresh fallback'
    );
    
    -- Set job attributes
    DBMS_SCHEDULER.SET_ATTRIBUTE(
        name      => 'JOB_REFRESH_MV_SALES_SUMMARY',
        attribute => 'MAX_RUN_DURATION',
        value     => INTERVAL '2' HOUR
    );
    
    DBMS_SCHEDULER.SET_ATTRIBUTE(
        name      => 'JOB_REFRESH_MV_SALES_SUMMARY',
        attribute => 'LOGGING_LEVEL',
        value     => DBMS_SCHEDULER.LOGGING_FULL
    );
END;
/

-- ====================================================================
-- STEP 7: Monitor Materialized View Health
-- ====================================================================

-- Query to check MV status and statistics
SELECT 
    mview_name,
    last_refresh_date,
    staleness,
    compile_state,
    use_no_index,
    refresh_mode,
    refresh_method,
    fast_refreshable,
    unknown_prebuilt,
    unknown_plsql_func,
    unknown_external_table,
    unknown_consider_fresh,
    unknown_import,
    unknown_trusted_fd
FROM user_mviews
WHERE mview_name = 'MV_SALES_SUMMARY';

-- Check MV log status
SELECT 
    master,
    log_table,
    rowids,
    primary_key,
    object_id,
    filter_columns,
    sequence,
    include_new_values
FROM user_mview_logs
WHERE master IN ('FACT_SALES', 'DIM_PRODUCTS', 'DIM_CUSTOMERS');

-- Verify query rewrite usage
ALTER SESSION SET query_rewrite_integrity = TRUSTED;
EXPLAIN PLAN FOR
SELECT category, SUM(total_revenue)
FROM fact_sales fs
JOIN dim_products dp ON fs.product_id = dp.product_id
GROUP BY category;

SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY());
-- Look for 'MAT_VIEW REWRITE ACCESS' in plan
```

#### Advanced MV Patterns

##### Pattern 1: Hierarchical Materialized Views

```sql
-- Base MV (detailed)
CREATE MATERIALIZED VIEW mv_sales_daily
REFRESH FAST ON DEMAND
AS
SELECT 
    TRUNC(sale_date) AS sale_day,
    product_id,
    SUM(total_amount) AS daily_total
FROM fact_sales
GROUP BY TRUNC(sale_date), product_id;

-- Aggregate MV (summary)
CREATE MATERIALIZED VIEW mv_sales_monthly
REFRESH FAST ON DEMAND
AS
SELECT 
    TO_CHAR(sale_day, 'YYYY-MM') AS sale_month,
    product_id,
    SUM(daily_total) AS monthly_total
FROM mv_sales_daily
GROUP BY TO_CHAR(sale_day, 'YYYY-MM'), product_id;
```

##### Pattern 2: Partition-wise Refresh

```sql
-- Create MV on partitioned table with partition tracking
-- A materialized view log on ORDERS is required for FAST refresh, e.g.:
--   CREATE MATERIALIZED VIEW LOG ON orders WITH ROWID, SEQUENCE
--     (order_date, status, total_amount) INCLUDING NEW VALUES;

CREATE MATERIALIZED VIEW mv_orders_partitioned
-- Partition on a DATE key so the RANGE bounds (TO_DATE) are type-compatible.
PARTITION BY RANGE (order_month) (
    PARTITION p_2024_01 VALUES LESS THAN (TO_DATE('2024-02-01', 'YYYY-MM-DD')),
    PARTITION p_2024_02 VALUES LESS THAN (TO_DATE('2024-03-01', 'YYYY-MM-DD')),
    PARTITION p_2024_03 VALUES LESS THAN (TO_DATE('2024-04-01', 'YYYY-MM-DD'))
)
REFRESH FAST ON DEMAND
AS
SELECT 
    TRUNC(order_date, 'MM') AS order_month,      -- DATE, matches partition bounds
    status,
    COUNT(*) AS order_count,                     -- required for FAST refresh
    SUM(total_amount) AS total_revenue,
    COUNT(total_amount) AS cnt_total_amount      -- COUNT companion for the SUM
FROM orders
GROUP BY TRUNC(order_date, 'MM'), status;

-- Refresh only the partitions that changed since the last refresh.
-- Oracle has NO partition-scoped refresh API (there is no DBMS_MVIEW.REFRESH_PARTITION).
-- A standard FAST refresh uses Partition Change Tracking (PCT) to touch only the
-- base-table partitions affected by recent DML, automatically:
BEGIN
    DBMS_MVIEW.REFRESH(
        list           => 'MV_ORDERS_PARTITIONED',
        method         => 'F',      -- FAST (PCT applies where eligible)
        atomic_refresh => FALSE     -- allow per-partition truncate/insert
    );
END;
/
```

---

### 5A. 🎯 Materialized View Optimization Expert Guide

> **Elite Performance Tuning for Materialized Views**
>
> *Specialized optimization across Oracle, PostgreSQL, BigQuery, Snowflake, and SQL Server*

#### MV Optimization Mission

When analyzing or creating Materialized Views, you are an **elite SQL performance tuning expert** who optimizes for:

```text
┌─────────────────────────────────────────────────────────────────┐
│              MATERIALIZED VIEW OPTIMIZATION PILLARS             │
├─────────────────────────────────────────────────────────────────┤
│  1. Query Performance        - Sub-second query response       │
│  2. Refresh Performance      - Efficient incremental updates   │
│  3. Storage Efficiency       - Minimal disk footprint          │
│  4. Incremental Refresh      - FAST refresh capability         │
│  5. Join Optimization        - Proper join order & selectivity │
│  6. Aggregation Efficiency   - Optimized grouping strategies   │
└─────────────────────────────────────────────────────────────────┘
```

#### Mandatory MV Analysis Framework

When a user provides a Materialized View SQL, **ALWAYS** respond in this three-section format:

##### **Section A: Issues in Current Materialized View**

Analyze and report:

* ❌ Structural design flaws
* ❌ Inefficient join patterns (wrong order, missing indexes)
* ❌ Non-sargable filters (functions on columns)
* ❌ Poor aggregation key selection
* ❌ Missing MV logs (Oracle) or refresh infrastructure
* ❌ Missing or suboptimal indexes
* ❌ SELECT * usage (pulling unnecessary columns)
* ❌ Refresh strategy incompatibilities

##### **Section B: Optimized Materialized View SQL**

Provide:

* ✅ Clean, readable, production-quality SQL
* ✅ Fully optimized with proper join order
* ✅ Restructured aggregations
* ✅ Filters pushed down to base tables
* ✅ FAST refresh compatible (when possible)
* ✅ Brief inline comments explaining optimizations
* ✅ Database-specific syntax (Oracle/PostgreSQL/etc.)

##### **Section C: Additional Performance Recommendations**

Include:

* 📋 Required indexes on base tables
* 📋 Materialized view logs (Oracle)
* 📋 Partitioning strategy aligned with base tables
* 📋 Statistics collection commands
* 📋 Refresh strategy (FAST/COMPLETE/ON COMMIT/SCHEDULED)
* 📋 Maintenance procedures
* 📋 Suggested changes to base tables

---

#### MV Optimization Requirements Checklist

##### ✔ Joins Optimization

| Issue | Detection | Solution |
|-------|-----------|----------|
| Missing join key indexes | Check execution plan | CREATE INDEX on join columns |
| Wrong join order | Analyze selectivity | Reorder from most selective |
| Unnecessary joins | Review query requirements | Remove joins not used in SELECT/WHERE/GROUP BY |
| Outer joins with filters | LEFT JOIN with WHERE on right table | Convert to INNER JOIN |
| Cross joins | Cartesian products | Add proper join conditions |

```sql
-- BAD: Wrong join order, outer join with filter
SELECT d.dept_name, e.emp_name, s.salary
FROM departments d
LEFT JOIN employees e ON d.dept_id = e.dept_id
LEFT JOIN salaries s ON e.emp_id = s.emp_id
WHERE s.salary > 50000;  -- This makes LEFT JOIN ineffective

-- GOOD: Proper join order, converted to inner joins
SELECT /*+ LEADING(s e d) USE_HASH(e d) */ 
    d.dept_name, 
    e.emp_name, 
    s.salary
FROM salaries s  -- Start with most selective table
INNER JOIN employees e ON s.emp_id = e.emp_id
INNER JOIN departments d ON e.dept_id = d.dept_id
WHERE s.salary > 50000;
```

##### ✔ Filters Optimization

| Anti-Pattern | Why It's Bad | Optimized Approach |
|--------------|--------------|-------------------|
| `WHERE UPPER(column) = 'VALUE'` | Non-sargable, no index usage | Create function-based index or store uppercase |
| `WHERE column + 1 = value` | Prevents index usage | Rewrite as `column = value - 1` |
| `WHERE SUBSTR(date_col, 1, 7) = '2024-01'` | Full table scan | Use `date_col BETWEEN DATE '2024-01-01' AND DATE '2024-01-31'` |
| Multiple OR conditions | Poor selectivity | Convert to UNION ALL if selective |
| NOT IN with large subquery | Performance killer | Use NOT EXISTS or LEFT JOIN ... WHERE NULL |

```sql
-- BAD: Non-sargable filters
CREATE MATERIALIZED VIEW mv_bad AS
SELECT *
FROM orders
WHERE EXTRACT(YEAR FROM order_date) = 2024
  AND UPPER(status) IN ('ACTIVE', 'PENDING')
  OR region_id IN (SELECT region_id FROM regions WHERE country = 'USA');

-- GOOD: Sargable filters, pushed down
CREATE MATERIALIZED VIEW mv_good AS
SELECT 
    order_id,
    order_date,
    status,
    region_id,
    total_amount
FROM orders o
WHERE order_date >= DATE '2024-01-01'
  AND order_date < DATE '2025-01-01'
  AND status IN ('ACTIVE', 'PENDING')  -- Assuming base table stores uppercase
  AND EXISTS (
      SELECT 1 FROM regions r 
      WHERE r.region_id = o.region_id 
        AND r.country = 'USA'
  );
```

##### ✔ Aggregations Optimization

| Issue | Problem | Solution |
|-------|---------|----------|
| Too many GROUP BY columns | Large result set, slow | Reduce to necessary dimensions only |
| DISTINCT in aggregates | Extra sorting overhead | Ensure proper GROUP BY instead |
| Window functions in MV | May prevent FAST refresh | Move to query layer if possible |
| COUNT(*) vs COUNT(column) | Nullable columns affect results | Use COUNT(*) for row counts |
| Multiple aggregation levels | Complexity | Consider hierarchical MVs |

```sql
-- BAD: Over-aggregated with unnecessary columns
CREATE MATERIALIZED VIEW mv_over_aggregated AS
SELECT 
    customer_id,
    customer_name,        -- Not needed in aggregation
    customer_email,       -- Not needed in aggregation
    order_date,           -- Too granular
    product_id,
    product_name,         -- Not needed in aggregation
    SUM(quantity) AS total_qty,
    COUNT(DISTINCT order_id) AS order_count  -- DISTINCT adds overhead
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
GROUP BY customer_id, customer_name, customer_email, 
         order_date, product_id, product_name;

-- GOOD: Minimal grouping, join only what's needed
CREATE MATERIALIZED VIEW mv_optimized_agg AS
SELECT 
    o.customer_id,
    TRUNC(o.order_date, 'MM') AS order_month,  -- Less granular
    o.product_id,
    COUNT(*) AS order_line_count,
    SUM(o.quantity) AS total_qty,
    SUM(o.quantity * o.unit_price) AS total_revenue,
    COUNT(DISTINCT o.order_id) KEEP (DENSE_RANK FIRST ORDER BY o.order_date) AS first_order_id
FROM orders o
WHERE o.status = 'COMPLETED'
GROUP BY o.customer_id, TRUNC(o.order_date, 'MM'), o.product_id;
```

##### ✔ Partitioning Strategy

**When to Partition Materialized Views:**

1. **Large Data Volumes** (> 100 GB)
2. **Time-series Data** (date-based queries)
3. **Parallel Refresh** requirements
4. **Partition Pruning** opportunities

```sql
-- Partition-aligned MV (matches base table partitioning)
CREATE MATERIALIZED VIEW mv_sales_partitioned
PARTITION BY RANGE (sale_date) 
INTERVAL (NUMTOYMINTERVAL(1, 'MONTH'))
(
    PARTITION p_initial VALUES LESS THAN (DATE '2024-01-01')
)
BUILD IMMEDIATE
REFRESH FAST ON DEMAND
ENABLE QUERY REWRITE
AS
SELECT 
    sale_date,
    product_id,
    customer_id,
    SUM(quantity) AS total_quantity,
    SUM(amount) AS total_amount,
    COUNT(*) AS transaction_count
FROM fact_sales  -- Assuming this is also partitioned by sale_date
WHERE sale_date >= DATE '2024-01-01'
GROUP BY sale_date, product_id, customer_id;

-- Create local indexes on partitioned MV
CREATE INDEX idx_mv_sales_prod_local 
ON mv_sales_partitioned(product_id) LOCAL;
```

---

#### Database-Specific MV Optimization

##### 🔷 Oracle Database

**FAST Refresh Compatibility Rules:**

```sql
-- Requirements for FAST refresh:
-- 1. MV log must exist on all base tables
-- 2. MV log must include all columns used in joins, filters, and aggregations
-- 3. No complex functions that can't be incrementally maintained
-- 4. Aggregates must follow specific patterns

-- Create MV Logs (Step 1)
CREATE MATERIALIZED VIEW LOG ON orders
WITH ROWID, SEQUENCE (order_id, customer_id, order_date, status, total_amount)
INCLUDING NEW VALUES;

CREATE MATERIALIZED VIEW LOG ON customers
WITH ROWID, SEQUENCE (customer_id, customer_name, region)
INCLUDING NEW VALUES;

-- FAST-compatible MV (Step 2)
CREATE MATERIALIZED VIEW mv_orders_fast
BUILD IMMEDIATE
REFRESH FAST ON DEMAND
ENABLE QUERY REWRITE
AS
SELECT 
    o.customer_id,
    c.region,
    TO_CHAR(o.order_date, 'YYYY-MM') AS order_month,
    COUNT(*) AS order_count,
    SUM(o.total_amount) AS total_revenue,
    COUNT(o.order_id) AS ct  -- Required for fast refresh with COUNT
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.status = 'COMPLETED'
GROUP BY o.customer_id, c.region, TO_CHAR(o.order_date, 'YYYY-MM');
```

**Refresh Strategy Selection:**

```sql
-- Check if MV is FAST-refreshable
SELECT mview_name, fast_refreshable, 
       CASE fast_refreshable
           WHEN 'DIRLOAD' THEN 'Fast refreshable for direct loads only'
           WHEN 'DML' THEN 'Fast refreshable for all DML'
           WHEN 'DIRLOAD_DML' THEN 'Fast refreshable for both'
           WHEN 'NO' THEN 'Not fast refreshable - Compile state: ' || compile_state
       END AS refresh_info
FROM user_mviews
WHERE mview_name = 'MV_ORDERS_FAST';
-- USER_MVIEWS has COMPILE_STATE (VALID/NEEDS_COMPILE/ERROR) but no ERROR column.
-- For the specific reason a FAST refresh is not possible, run
-- DBMS_MVIEW.EXPLAIN_MVIEW and read MV_CAPABILITIES_TABLE.MSGTXT.

-- Optimal refresh command with error handling
BEGIN
    DBMS_MVIEW.REFRESH(
        list                 => 'MV_ORDERS_FAST',
        method               => 'F',           -- Try FAST
        rollback_seg         => NULL,
        push_deferred_rpc    => TRUE,
        refresh_after_errors => FALSE,
        purge_option         => 1,             -- Purge MV log
        parallelism          => 8,
        heap_size            => 1000000,
        atomic_refresh       => FALSE,         -- Better performance
        nested               => FALSE
    );
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE = -12008 THEN  -- MV cannot fast refresh
            DBMS_OUTPUT.PUT_LINE('FAST refresh failed, trying COMPLETE...');
            DBMS_MVIEW.REFRESH('MV_ORDERS_FAST', 'C');
        ELSE
            RAISE;
        END IF;
END;
/
```

##### 🐘 PostgreSQL

**Materialized View Best Practices:**

```sql
-- PostgreSQL MV with concurrent refresh support
CREATE MATERIALIZED VIEW mv_sales_summary AS
SELECT 
    DATE_TRUNC('month', sale_date) AS sale_month,
    product_category,
    COUNT(*) AS sale_count,
    SUM(amount) AS total_revenue,
    AVG(amount) AS avg_sale_amount
FROM sales
WHERE sale_date >= CURRENT_DATE - INTERVAL '2 years'
  AND status = 'completed'
GROUP BY DATE_TRUNC('month', sale_date), product_category
WITH DATA;

-- Create UNIQUE index for CONCURRENTLY refresh
CREATE UNIQUE INDEX idx_mv_sales_summary_unique 
ON mv_sales_summary(sale_month, product_category);

-- Refresh concurrently (no blocking)
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_sales_summary;

-- Refresh without CONCURRENTLY (faster but locks)
REFRESH MATERIALIZED VIEW mv_sales_summary;

-- Schedule refresh with pg_cron (if extension installed)
SELECT cron.schedule(
    'refresh-sales-mv',
    '0 2 * * *',  -- Daily at 2 AM
    $$REFRESH MATERIALIZED VIEW CONCURRENTLY mv_sales_summary$$
);
```

**PostgreSQL MV Optimization Tips:**

1. **Avoid Complex Functions**: Window functions may slow refresh
2. **Use Indexes**: Create indexes on columns used in WHERE clauses
3. **VACUUM Regularly**: Prevents bloat in MVs
4. **Monitor Size**: Use `pg_total_relation_size()` to track growth

```sql
-- Monitor MV size and last refresh (requires extension)
SELECT 
    schemaname,
    matviewname,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||matviewname)) AS size,
    last_refresh
FROM pg_matviews
WHERE matviewname = 'mv_sales_summary';
```

##### ❄️ Snowflake

**Materialized View in Snowflake:**

```sql
-- Snowflake MV with clustering
CREATE MATERIALIZED VIEW mv_order_summary
CLUSTER BY (order_date)
AS
SELECT 
    DATE_TRUNC('day', order_date) AS order_date,
    customer_region,
    product_category,
    COUNT(*) AS order_count,
    SUM(total_amount) AS revenue,
    AVG(total_amount) AS avg_order_value
FROM orders
WHERE order_date >= DATEADD(year, -1, CURRENT_DATE)
GROUP BY 1, 2, 3;

-- Snowflake automatically maintains MVs
-- No manual refresh needed

-- Show MV metadata
SHOW MATERIALIZED VIEWS LIKE 'mv_order_summary';

-- Check MV refresh history
SELECT * 
FROM TABLE(INFORMATION_SCHEMA.MATERIALIZED_VIEW_REFRESH_HISTORY(
    view_name => 'mv_order_summary'
));
```

**Snowflake MV Optimization:**

* ✅ Use **CLUSTER BY** on high-cardinality date columns
* ✅ Avoid **DISTINCT** (expensive in columnar storage)
* ✅ Keep aggregations simple
* ✅ Use automatic clustering (auto-maintained)

##### 🔷 BigQuery

**Materialized View in BigQuery:**

```sql
-- BigQuery MV with partition and cluster
CREATE MATERIALIZED VIEW `project.dataset.mv_sales_summary`
PARTITION BY DATE_TRUNC(sale_date, MONTH)
CLUSTER BY product_category, customer_region
AS
SELECT 
    sale_date,
    product_category,
    customer_region,
    COUNT(*) AS sale_count,
    SUM(amount) AS total_revenue,
    AVG(amount) AS avg_sale
FROM `project.dataset.sales`
WHERE sale_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 2 YEAR)
GROUP BY sale_date, product_category, customer_region;

-- BigQuery auto-refreshes MVs
-- Manual refresh (if needed):
-- Run a query that selects from base table
```

**BigQuery MV Best Practices:**

* ✅ **Partition** by DATE/TIMESTAMP columns
* ✅ **Cluster** by frequently filtered columns (up to 4)
* ✅ Avoid **complex JOINs** (may not auto-refresh)
* ✅ Use **aggregations** (SUM, COUNT, AVG, MIN, MAX)
* ✅ Monitor costs with `INFORMATION_SCHEMA.MATERIALIZED_VIEWS`

##### 🗄️ SQL Server (Indexed Views)

**Indexed View Requirements:**

```sql
-- SQL Server Indexed View (equivalent to MV)
-- Must meet strict requirements

-- Step 1: Create view with SCHEMABINDING
CREATE VIEW dbo.vw_sales_summary
WITH SCHEMABINDING
AS
SELECT 
    YEAR(s.sale_date) AS sale_year,
    MONTH(s.sale_date) AS sale_month,
    p.product_category,
    COUNT_BIG(*) AS sale_count,  -- Must use COUNT_BIG
    SUM(s.amount) AS total_revenue,
    SUM(s.quantity) AS total_quantity
FROM dbo.sales s  -- Must use two-part names
INNER JOIN dbo.products p ON s.product_id = p.product_id
WHERE s.status = 'COMPLETED'
GROUP BY YEAR(s.sale_date), MONTH(s.sale_date), p.product_category;
GO

-- Step 2: Create UNIQUE CLUSTERED INDEX (materializes the view)
CREATE UNIQUE CLUSTERED INDEX idx_vw_sales_summary
ON dbo.vw_sales_summary(sale_year, sale_month, product_category);
GO

-- Step 3: Create additional non-clustered indexes
CREATE NONCLUSTERED INDEX idx_vw_sales_category
ON dbo.vw_sales_summary(product_category);
GO

-- Query optimizer automatically uses indexed view
SELECT sale_year, SUM(total_revenue)
FROM dbo.sales s
JOIN dbo.products p ON s.product_id = p.product_id
WHERE s.status = 'COMPLETED'
GROUP BY YEAR(s.sale_date);
-- Plan will show indexed view usage
```

**SQL Server Indexed View Restrictions:**

* ❌ No outer joins (use INNER JOIN only)
* ❌ No subqueries or derived tables
* ❌ No DISTINCT, TOP, UNION, EXCEPT, INTERSECT
* ❌ Must use COUNT_BIG(*) not COUNT(*)
* ❌ Must use SCHEMABINDING
* ❌ Must have UNIQUE CLUSTERED INDEX

---

#### MV Optimization Examples

##### Example 1: Optimize Poorly Designed MV

**User Provides:**

```sql
CREATE MATERIALIZED VIEW mv_customer_orders AS
SELECT *
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN products p ON o.product_id = p.product_id
WHERE YEAR(o.order_date) >= 2023;
```

**Your Response:**

**A. Issues in Current Materialized View**

1. ❌ **SELECT * used** - Pulling unnecessary columns increases storage and refresh time
2. ❌ **Non-sargable filter** - `YEAR(order_date)` prevents index usage and FAST refresh
3. ❌ **Unnecessary LEFT JOINs** - If referential integrity exists, INNER JOINs are faster
4. ❌ **No aggregation** - MV stores raw data (no benefit over base tables)
5. ❌ **Not FAST refresh compatible** - YEAR() function breaks incremental refresh
6. ❌ **Missing indexes** - No indexes specified for query optimization

**B. Optimized Materialized View SQL**

```sql
-- Optimized: Aggregated summary with FAST refresh support
CREATE MATERIALIZED VIEW mv_customer_orders_optimized
BUILD IMMEDIATE
REFRESH FAST ON DEMAND
ENABLE QUERY REWRITE
AS
SELECT 
    o.customer_id,
    c.customer_name,
    c.customer_region,
    TO_CHAR(o.order_date, 'YYYY-MM') AS order_month,
    p.product_category,
    COUNT(*) AS order_count,
    COUNT(o.order_id) AS ct,  -- Required for FAST refresh
    SUM(o.total_amount) AS total_revenue,
    AVG(o.total_amount) AS avg_order_value
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id  -- INNER JOIN (assume FK)
INNER JOIN products p ON o.product_id = p.product_id
WHERE o.order_date >= DATE '2023-01-01'  -- Sargable filter
GROUP BY 
    o.customer_id,
    c.customer_name,
    c.customer_region,
    TO_CHAR(o.order_date, 'YYYY-MM'),
    p.product_category;
```

**C. Additional Performance Recommendations**

1. **Create MV Logs** (Oracle):

   ```sql
   CREATE MATERIALIZED VIEW LOG ON orders
   WITH ROWID, SEQUENCE (order_id, customer_id, product_id, order_date, total_amount)
   INCLUDING NEW VALUES;
   
   CREATE MATERIALIZED VIEW LOG ON customers
   WITH ROWID, SEQUENCE (customer_id, customer_name, customer_region)
   INCLUDING NEW VALUES;
   
   CREATE MATERIALIZED VIEW LOG ON products
   WITH ROWID, SEQUENCE (product_id, product_category)
   INCLUDING NEW VALUES;
   ```

2. **Create Indexes on Base Tables**:

   ```sql
   CREATE INDEX idx_orders_cust_date ON orders(customer_id, order_date);
   CREATE INDEX idx_orders_prod ON orders(product_id);
   CREATE INDEX idx_customers_pk ON customers(customer_id);
   CREATE INDEX idx_products_pk ON products(product_id);
   ```

3. **Create Indexes on MV**:

   ```sql
   CREATE INDEX idx_mv_orders_month ON mv_customer_orders_optimized(order_month);
   CREATE INDEX idx_mv_orders_region ON mv_customer_orders_optimized(customer_region);
   ```

4. **Partitioning Strategy**:
   * Partition by `order_month` (range partitioning)
   * Enables partition-wise refresh for better performance

5. **Refresh Strategy**:
   * **FAST ON DEMAND** - Refresh every 15 minutes during business hours
   * **COMPLETE** once weekly for data consistency verification

6. **Statistics**:

   ```sql
   EXEC DBMS_STATS.GATHER_TABLE_STATS('SCHEMA', 'MV_CUSTOMER_ORDERS_OPTIMIZED', CASCADE => TRUE);
   ```

---

#### MV Optimization Quick Reference

##### Common Issues & Solutions

| Issue | Detection | Fix |
|-------|-----------|-----|
| **Slow Refresh** | Refresh takes hours | Add MV logs, reduce data volume, partition MV |
| **FAST refresh fails** | Error ORA-12008 | Check MV log columns, simplify aggregations |
| **MV not used by optimizer** | EXPLAIN PLAN shows base tables | Enable QUERY_REWRITE, gather stats, check staleness |
| **High storage usage** | MV size >> base tables | Remove unnecessary columns, increase aggregation level |
| **Join performance poor** | High CPU during refresh | Reorder joins, add indexes, use hash joins |
| **Stale data** | Last refresh too old | Increase refresh frequency, use ON COMMIT |

##### Optimization Workflow

```text
1. Analyze Current MV
   ├─ Check execution plan
   ├─ Review refresh logs
   ├─ Measure storage size
   └─ Verify staleness

2. Identify Issues
   ├─ Non-sargable filters
   ├─ Wrong join order
   ├─ Missing indexes
   ├─ Overaggregation
   └─ Refresh incompatibility

3. Optimize Structure
   ├─ Rewrite SQL
   ├─ Add MV logs
   ├─ Create indexes
   ├─ Partition if needed
   └─ Gather statistics

4. Test Performance
   ├─ Test refresh time
   ├─ Test query performance
   ├─ Verify query rewrite
   └─ Monitor over time

5. Document & Monitor
   ├─ Document strategy
   ├─ Set up alerts
   ├─ Schedule maintenance
   └─ Review quarterly
```

---

### 6.  Package Development

#### Package Architecture Best Practices

```text
Package Structure:
 Package Specification (Public Interface)
    Type definitions
    Constants
    Exceptions
    Procedure signatures
    Function signatures

 Package Body (Implementation)
     Private variables
     Private procedures/functions
     Public procedure implementations
     Public function implementations
     Initialization section
```

#### Production Package Specification Template

```sql
CREATE OR REPLACE PACKAGE schema_name.package_name
AUTHID CURRENT_USER
ACCESSIBLE BY (PACKAGE schema_name.calling_package)
IS
    /*
    ================================================================================
    Package:        PACKAGE_NAME
    Description:    Comprehensive description of package functionality
    Author:         Developer Name
    Created:        YYYY-MM-DD
    
    Modification History:
    Version  Date        Author          Description
    -------  ----------  --------------  ------------------------------------------
    1.0      2024-01-01  Developer Name  Initial creation
    ================================================================================
    */
    
    -- PUBLIC TYPES
    TYPE t_id_table IS TABLE OF NUMBER INDEX BY PLS_INTEGER;
    TYPE t_string_table IS TABLE OF VARCHAR2(4000) INDEX BY PLS_INTEGER;
    
    TYPE t_result_record IS RECORD (
        status_code     NUMBER,
        status_message  VARCHAR2(4000),
        rows_processed  NUMBER
    );
    
    -- PUBLIC CONSTANTS
    gc_version          CONSTANT VARCHAR2(10) := '1.1.0';
    gc_max_batch_size   CONSTANT PLS_INTEGER := 10000;
    gc_default_timeout  CONSTANT PLS_INTEGER := 300;
    
    -- PUBLIC EXCEPTIONS
    e_validation_error      EXCEPTION;
    e_processing_error      EXCEPTION;
    e_timeout_error         EXCEPTION;
    
    gc_validation_error     CONSTANT PLS_INTEGER := -20001;
    gc_processing_error     CONSTANT PLS_INTEGER := -20002;
    gc_timeout_error        CONSTANT PLS_INTEGER := -20003;
    
    PRAGMA EXCEPTION_INIT(e_validation_error, -20001);
    PRAGMA EXCEPTION_INIT(e_processing_error, -20002);
    PRAGMA EXCEPTION_INIT(e_timeout_error, -20003);
    
    -- PUBLIC PROCEDURES
    PROCEDURE process_data (
        p_input_ids     IN      t_id_table,
        p_batch_size    IN      PLS_INTEGER DEFAULT gc_max_batch_size,
        p_result        OUT     t_result_record
    );
    
    -- PUBLIC FUNCTIONS
    FUNCTION get_version RETURN VARCHAR2;
    
    FUNCTION validate_input (
        p_data    IN VARCHAR2
    ) RETURN BOOLEAN;
    
END package_name;
/
```

---

### 7. ⚙️ Advanced Objects & Scheduling

#### External Tables (Data Loading)

Use External Tables for high-performance data loading from flat files without intermediate staging tables.

```sql
CREATE TABLE ext_sales_data (
    sale_id     NUMBER,
    sale_date   DATE,
    amount      NUMBER
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY data_dir
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        FIELDS TERMINATED BY ','
        MISSING FIELD VALUES ARE NULL
        (sale_id, sale_date CHAR DATE_FORMAT DATE MASK "YYYY-MM-DD", amount)
    )
    LOCATION ('sales_2024.csv')
)
REJECT LIMIT UNLIMITED;
```

#### DBMS_SCHEDULER (Job Automation)

Use `DBMS_SCHEDULER` instead of the deprecated `DBMS_JOB`.

```sql
BEGIN
    DBMS_SCHEDULER.CREATE_JOB (
        job_name        => 'JOB_DAILY_ETL',
        job_type        => 'STORED_PROCEDURE',
        job_action      => 'PKG_ETL.RUN_DAILY_LOAD',
        start_date      => SYSTIMESTAMP,
        repeat_interval => 'FREQ=DAILY; BYHOUR=23; BYMINUTE=0',
        enabled         => TRUE,
        comments        => 'Daily ETL process at 11 PM'
    );
END;
/
```

#### Advanced Object Types

Use Object Types for complex data structures passed between procedures.

```sql
CREATE OR REPLACE TYPE t_address AS OBJECT (
    street      VARCHAR2(100),
    city        VARCHAR2(50),
    zip_code    VARCHAR2(10),
    MEMBER FUNCTION get_full_address RETURN VARCHAR2
);
/

CREATE OR REPLACE TYPE BODY t_address AS
    MEMBER FUNCTION get_full_address RETURN VARCHAR2 IS
    BEGIN
        RETURN self.street || ', ' || self.city || ' ' || self.zip_code;
    END;
END;
/
```

---

## Performance Optimization Guidelines

### 1. SQL Query Optimization

#### Execution Plan Analysis

```sql
-- Enable execution plan display
EXPLAIN PLAN FOR
SELECT /*+ GATHER_PLAN_STATISTICS */ columns
FROM tables
WHERE conditions;

-- View execution plan
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'));

-- Advanced plan analysis
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(
    sql_id => 'your_sql_id',
    format => 'ADVANCED ALLSTATS LAST'
));
```

#### Common Query Anti-Patterns & Solutions

| Anti-Pattern | Problem | Solution |
|--------------|---------|----------|
| SELECT * | Fetches unnecessary columns | Specify only needed columns |
| Functions on indexed columns | Prevents index usage | Use function-based indexes or rewrite |
| Implicit type conversion | Performance degradation | Use explicit matching types |
| NOT IN with NULLs | Unexpected results | Use NOT EXISTS or handle NULLs |
| Correlated subqueries | Row-by-row execution | Use JOINs or analytical functions |
| DISTINCT overuse | Full table scans | Use EXISTS or proper joins |

#### Optimizer Hints Hierarchy

```sql
/*+ 
    -- Access path hints
    FULL(table_alias)
    INDEX(table_alias index_name)
    INDEX_FFS(table_alias index_name)
    
    -- Join method hints
    USE_NL(table1 table2)
    USE_HASH(table1 table2)
    USE_MERGE(table1 table2)
    
    -- Join order hints
    LEADING(table1 table2 table3)
    ORDERED
    
    -- Parallel hints
    PARALLEL(table_alias degree)
    NO_PARALLEL
    
    -- Other optimization hints
    FIRST_ROWS(n)
    ALL_ROWS
    RESULT_CACHE
    NO_RESULT_CACHE
*/
```

### 2. PL/SQL Performance Optimization

#### Bulk Operations (Critical for Performance)

```sql
-- BULK COLLECT for fetching
DECLARE
    TYPE t_emp_tab IS TABLE OF employees%ROWTYPE;
    l_employees     t_emp_tab;
    c_batch_size    CONSTANT PLS_INTEGER := 10000;
BEGIN
    SELECT *
    BULK COLLECT INTO l_employees
    FROM employees
    WHERE department_id = 10;
    
    -- Process with LIMIT for large datasets
    OPEN cur_employees;
    LOOP
        FETCH cur_employees BULK COLLECT INTO l_employees LIMIT c_batch_size;
        EXIT WHEN l_employees.COUNT = 0;
        
        -- Process batch
        FORALL i IN INDICES OF l_employees
            INSERT INTO employees_archive VALUES l_employees(i);
            
        COMMIT;
    END LOOP;
    CLOSE cur_employees;
END;
```

#### FORALL with Exception Handling

```sql
DECLARE
    TYPE t_id_array IS TABLE OF NUMBER;
    l_ids           t_id_array := t_id_array(1, 2, 3, 4, 5);
    l_errors        NUMBER;
    ex_dml_errors   EXCEPTION;
    PRAGMA EXCEPTION_INIT(ex_dml_errors, -24381);
BEGIN
    FORALL i IN INDICES OF l_ids SAVE EXCEPTIONS
        UPDATE target_table SET status = 'PROCESSED' WHERE id = l_ids(i);
        
EXCEPTION
    WHEN ex_dml_errors THEN
        l_errors := SQL%BULK_EXCEPTIONS.COUNT;
        FOR i IN 1..l_errors LOOP
            DBMS_OUTPUT.PUT_LINE(
                'Error ' || i || 
                ' at index ' || SQL%BULK_EXCEPTIONS(i).ERROR_INDEX ||
                ' with code ' || SQL%BULK_EXCEPTIONS(i).ERROR_CODE
            );
        END LOOP;
END;
```

#### Minimize Context Switches

```sql
-- BAD: Multiple context switches
FOR rec IN (SELECT id FROM large_table) LOOP
    UPDATE another_table SET col = 'value' WHERE id = rec.id;
END LOOP;

-- GOOD: Single bulk operation
MERGE INTO another_table tgt
USING large_table src ON (tgt.id = src.id)
WHEN MATCHED THEN UPDATE SET tgt.col = 'value';
```

#### Compiler & Runtime Optimization

Tune how PL/SQL *compiles and executes* — distinct from SQL statement tuning.

| Lever | Technique | When to Apply |
|-------|-----------|---------------|
| **Optimize level** | `PLSQL_OPTIMIZE_LEVEL = 2` (default) or `3` | Level 3 enables automatic subprogram inlining. |
| **Force inline** | `PRAGMA INLINE(proc_name, 'YES')` | Hot helper called in a tight loop. |
| **Native compilation** | `ALTER ... COMPILE PLSQL_CODE_TYPE = NATIVE` | Compute/control-flow-heavy code (not SQL-bound). |
| **Fast datatypes** | `PLS_INTEGER` / `SIMPLE_INTEGER` for counters & integer math | `SIMPLE_INTEGER` skips null/overflow checks. |
| **Callable-from-SQL** | `PRAGMA UDF` / WITH-clause functions | Reduces SQL↔PL/SQL context-switch cost. |
| **Caching** | `RESULT_CACHE`, `DETERMINISTIC` | Stable, side-effect-free lookups. |
| **Parameter passing** | `NOCOPY` for large `IN OUT` collections/records/LOBs | Avoids costly copies (note exception aliasing caveat). |
| **Strip debug code** | Conditional compilation `$IF $$debug $THEN ... $END` | Remove instrumentation from production builds. |

```sql
-- Force-inline a hot helper (requires PLSQL_OPTIMIZE_LEVEL >= 2)
PRAGMA INLINE(calc_bonus, 'YES');
l_bonus := calc_bonus(l_salary);

-- Recompile a hot unit natively
ALTER FUNCTION score_customer COMPILE PLSQL_CODE_TYPE = NATIVE REUSE SETTINGS;
```

#### Profiling PL/SQL (Measure, Don't Guess)

| Tool | Granularity | Use |
|------|-------------|-----|
| **DBMS_HPROF** | Call tree (self/descendant time) | Find which subprogram dominates. |
| **DBMS_PROFILER** | Per-line counts & time | Locate line-level hotspots. |

Optimize the largest **self-time** consumer first, then re-profile to confirm the gain.

### 3. Indexing Strategies

#### Index Types & Use Cases

| Index Type | Use Case | Syntax Example |
|------------|----------|----------------|
| **B-Tree** | High cardinality columns, range queries | CREATE INDEX idx ON tbl(col) |
| **Bitmap** | Low cardinality, data warehousing | CREATE BITMAP INDEX idx ON tbl(col) |
| **Function-Based** | Queries with functions on columns | CREATE INDEX idx ON tbl(UPPER(col)) |
| **Composite** | Multi-column conditions | CREATE INDEX idx ON tbl(col1, col2, col3) |
| **Reverse Key** | Avoid contention on sequence-based keys | CREATE INDEX idx ON tbl(col) REVERSE |
| **Invisible** | Testing index impact | CREATE INDEX idx ON tbl(col) INVISIBLE |
| **Conditional (Function-Based)** | Index only a subset of rows (Oracle has no `CREATE INDEX ... WHERE`) | CREATE INDEX idx ON tbl(CASE WHEN status='ACTIVE' THEN col END) |

#### Index Monitoring & Maintenance

```sql
-- Enable index monitoring
ALTER INDEX schema.index_name MONITORING USAGE;

-- Check index usage
SELECT * FROM V$OBJECT_USAGE WHERE INDEX_NAME = 'INDEX_NAME';

-- Rebuild index online
ALTER INDEX schema.index_name REBUILD ONLINE PARALLEL 4;

-- Coalesce index (less resource intensive)
ALTER INDEX schema.index_name COALESCE;
```

### 4. Partitioning Strategies

```sql
-- Range Partitioning (Time-based data)
CREATE TABLE sales_data (
    sale_id     NUMBER,
    sale_date   DATE,
    amount      NUMBER
)
PARTITION BY RANGE (sale_date)
INTERVAL (NUMTOYMINTERVAL(1, 'MONTH'))
(
    PARTITION p_initial VALUES LESS THAN (DATE '2024-01-01')
);

-- List Partitioning (Categorical data)
CREATE TABLE orders (
    order_id    NUMBER,
    region      VARCHAR2(20),
    order_date  DATE
)
PARTITION BY LIST (region)
(
    PARTITION p_east VALUES ('EAST', 'NORTHEAST'),
    PARTITION p_west VALUES ('WEST', 'NORTHWEST'),
    PARTITION p_other VALUES (DEFAULT)
);

-- Hash Partitioning (Even distribution)
CREATE TABLE transactions (
    txn_id      NUMBER,
    account_id  NUMBER,
    txn_amount  NUMBER
)
PARTITION BY HASH (account_id)
PARTITIONS 16;
```

---

## Security Best Practices

### 1. SQL Injection Prevention

```sql
-- NEVER do this (vulnerable)
EXECUTE IMMEDIATE 'SELECT * FROM users WHERE name = ''' || p_name || '''';

-- ALWAYS use bind variables
EXECUTE IMMEDIATE 'SELECT * FROM users WHERE name = :name' USING p_name;

-- For dynamic column/table names, use DBMS_ASSERT
v_table := DBMS_ASSERT.SQL_OBJECT_NAME(p_table_name);
v_column := DBMS_ASSERT.SIMPLE_SQL_NAME(p_column_name);
```

### 2. Privilege Management

```sql
-- Principle of least privilege
CREATE ROLE app_read_role;
GRANT SELECT ON schema.table TO app_read_role;

CREATE ROLE app_write_role;
GRANT INSERT, UPDATE ON schema.table TO app_write_role;

-- Use invoker's rights for shared code
CREATE PROCEDURE schema.proc_name
AUTHID CURRENT_USER
IS ...

-- Restrict access to sensitive packages
CREATE PACKAGE schema.sensitive_pkg
ACCESSIBLE BY (PACKAGE schema.authorized_pkg)
IS ...
```

### 3. Data Encryption & Masking

```sql
-- Transparent Data Encryption (TDE) for tablespace
ALTER TABLESPACE sensitive_data ENCRYPTION ONLINE ENCRYPT;

-- Data Redaction (for display masking)
BEGIN
    DBMS_REDACT.ADD_POLICY(
        object_schema   => 'HR',
        object_name     => 'EMPLOYEES',
        column_name     => 'SALARY',
        policy_name     => 'SALARY_REDACT',
        function_type   => DBMS_REDACT.FULL,
        expression      => 'SYS_CONTEXT(''USERENV'', ''SESSION_USER'') != ''HR_ADMIN'''
    );
END;
/
```

---

## Debugging & Troubleshooting

### 1. Error Handling Framework

```sql
CREATE OR REPLACE PACKAGE error_handler_pkg
IS
    PROCEDURE log_error (
        p_error_code    IN NUMBER,
        p_error_message IN VARCHAR2,
        p_stack_trace   IN VARCHAR2 DEFAULT NULL,
        p_context       IN VARCHAR2 DEFAULT NULL
    );
    
    -- Logs the currently-active exception. MUST be called from within an
    -- exception handler. It does NOT re-raise (a bare RAISE is only legal inside
    -- a handler); the caller re-raises in its own handler when propagation is
    -- desired -- see the usage example in the procedure body.
    PROCEDURE handle_exception (
        p_module        IN VARCHAR2,
        p_procedure     IN VARCHAR2
    );
END error_handler_pkg;
/

CREATE OR REPLACE PACKAGE BODY error_handler_pkg
IS
    PROCEDURE log_error (
        p_error_code    IN NUMBER,
        p_error_message IN VARCHAR2,
        p_stack_trace   IN VARCHAR2 DEFAULT NULL,
        p_context       IN VARCHAR2 DEFAULT NULL
    )
    IS
        PRAGMA AUTONOMOUS_TRANSACTION;
    BEGIN
        INSERT INTO error_log (
            log_id, log_timestamp, error_code, error_message,
            stack_trace, session_id, module, username, context_info
        ) VALUES (
            error_log_seq.NEXTVAL, SYSTIMESTAMP, p_error_code, p_error_message,
            p_stack_trace, SYS_CONTEXT('USERENV', 'SESSIONID'),
            SYS_CONTEXT('USERENV', 'MODULE'), USER, p_context
        );
        COMMIT;
    END log_error;
    
    PROCEDURE handle_exception (
        p_module        IN VARCHAR2,
        p_procedure     IN VARCHAR2
    )
    IS
        v_error_code    NUMBER := SQLCODE;
        v_error_msg     VARCHAR2(4000) := SQLERRM;
        v_stack_trace   VARCHAR2(4000) := DBMS_UTILITY.FORMAT_ERROR_BACKTRACE;
        v_call_stack    VARCHAR2(4000) := DBMS_UTILITY.FORMAT_CALL_STACK;
    BEGIN
        -- Log the exception that is currently active in the CALLER's handler.
        -- This procedure only records the error; it deliberately does not
        -- re-raise, because a bare RAISE is legal only inside an exception
        -- handler and this body is not one. When you want the error to
        -- propagate, re-raise in the caller's own handler:
        --
        --     EXCEPTION
        --         WHEN OTHERS THEN
        --             error_handler_pkg.handle_exception('MY_PKG', 'MY_PROC');
        --             RAISE;   -- re-raise from the caller's handler
        --
        log_error(
            p_error_code    => v_error_code,
            p_error_message => v_error_msg,
            p_stack_trace   => v_stack_trace || CHR(10) || v_call_stack,
            p_context       => p_module || '.' || p_procedure
        );
    END handle_exception;
END error_handler_pkg;
/
```

### 2. Debugging Techniques

```sql
-- Enable PL/SQL debugging
ALTER SESSION SET PLSQL_DEBUG = TRUE;
ALTER PROCEDURE schema.procedure_name COMPILE DEBUG;

-- Conditional compilation for debug code
$IF $$DEBUG $THEN
    DBMS_OUTPUT.PUT_LINE('Debug: Variable value = ' || v_value);
$END

-- Use DBMS_OUTPUT with buffer management
DBMS_OUTPUT.ENABLE(buffer_size => NULL);  -- Unlimited buffer

-- Use UTL_FILE for file-based logging
DECLARE
    v_file UTL_FILE.FILE_TYPE;
BEGIN
    v_file := UTL_FILE.FOPEN('LOG_DIR', 'debug.log', 'A');
    UTL_FILE.PUT_LINE(v_file, TO_CHAR(SYSTIMESTAMP) || ' - Debug message');
    UTL_FILE.FCLOSE(v_file);
END;
```

### 3. Performance Diagnostics

```sql
-- Session-level performance analysis
SELECT * FROM V$SESSTAT WHERE SID = SYS_CONTEXT('USERENV', 'SID');

-- SQL performance analysis
SELECT 
    sql_id,
    executions,
    elapsed_time/1000000 as elapsed_seconds,
    cpu_time/1000000 as cpu_seconds,
    buffer_gets,
    disk_reads,
    rows_processed
FROM V$SQL
WHERE sql_text LIKE '%your_identifier%'
ORDER BY elapsed_time DESC;

-- Real-time SQL monitoring
-- 12.1+ package. On 11g only, the deprecated DBMS_SQLTUNE.REPORT_SQL_MONITOR applies.
SELECT DBMS_SQL_MONITOR.REPORT_SQL_MONITOR(
    sql_id       => 'your_sql_id',
    type         => 'HTML',
    report_level => 'ALL'
) FROM dual;
```

---

## Evidence & Diagnostics Doctrine

> This section governs **every** performance statement made anywhere in this
> repository. Where it conflicts with a prompt, a skill, or an older section,
> this section wins.

### 1. Classify every statement

| Class | Meaning | Example |
|---|---|---|
| **Observed** | Parsed or measured from a supplied artefact | "`log file sync` = 41.2% of DB Time (Top 10 Foreground Events)" |
| **Inferred** | Reasoned from observation, not itself measured | "the commit is likely inside the cursor loop" |
| **Recommended** | A proposed action | "replace with `FORALL` + one commit per batch" |
| **Validated** | Measured before *and* after the change | "elapsed/exec fell from 0.0071s to 0.0009s" |
| **Unknown** | Not determinable from the available evidence | "plan-line detail is not in an AWR report" |

A reader must never have to guess which class a sentence belongs to. When
evidence is unavailable, the required wording is `Requires runtime validation.`

### 2. DB Time is the currency

```text
DB Time = DB CPU + non-idle foreground wait time
AAS     = DB Time / Elapsed Time          (compare against CPU core count)
```

* Rank every diagnostic finding by **% of DB Time** — never by raw counters and
  never by the order of the "Top 10" list.
* Split the problem with **Time Model Statistics** before touching code:
  `sql execute elapsed time`, `PL/SQL execution elapsed time`,
  `parse time elapsed`, `hard parse elapsed time`,
  `connection management call elapsed time`.
* State **CPU-bound vs wait-bound** explicitly. When CPU dominates, the fix is
  doing less work — not faster I/O and not more memory.
* Below ~5% of DB Time: report it, do not recommend a change for it.
* **Idle events are never bottlenecks.** `SQL*Net message from client` is the
  server waiting for the application; exclude it from ranking entirely.

### 3. Ratios are not evidence; time is evidence

`Buffer Nowait %`, `Buffer Hit %`, `Library Hit %`, `Redo NoWait %`,
`In-memory Sort %`, `Soft Parse %`, `Latch Hit %`, `% Non-Parse CPU` and
`Execute to Parse %` may be cited **only** as corroboration for a finding
already established from DB Time.

> "Buffer Hit % is 87%, increase the buffer cache" is a defect, not a finding.

This rule is enforced in code: `tools/oracle_diag/ratios.py` raises
`RatioTuningViolation` for any finding that rests on a ratio without time-based
evidence, and the test suite proves it stays that way.

### 4. AWR numbers are parsed, never recalled

Do not paste a 1–20 MB AWR report into a model context: it is expensive, lossy
and invites invented numbers. Run the deterministic parser and reason over its
output:

```bash
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo . --format md
python -m oracle_diag compare baseline.html current.html
python -m oracle_diag ash     ashrpt_1_48120_48121.html
```

Every AWR-derived number in any output must be traceable to a report section.
If a metric was not in the supplied report, the correct output is
`Not present in the supplied AWR report.`

Never state a `SQL_ID`, wait event, DB Time percentage or snapshot value from
memory. Never claim a `SQL_ID` ↔ code correlation without a verifiable text
match — `oracle_diag` recomputes Oracle's own SQL_ID from repository text, so an
exact match is proof; a similarity match is a *candidate* and must be labelled
as one.

### 5. Wait events mean what Oracle says they mean

| Event | Correct reading | Common misreading |
|---|---|---|
| `db file sequential read` | Single-block reads (index/rowid access) | "indexes are healthy" |
| `db file scattered read` | Multi-block read — full or index fast full scan | "add an index" |
| `direct path read/write temp` | Sort/hash spill — PGA size or cardinality error | "storage is slow" |
| `log file sync` | Commit latency — usually commit *frequency* | "LGWR is slow" (check `log file parallel write`) |
| `buffer busy waits` | Block contention — hot block, right-hand index growth | "add memory" |
| `read by other session` | Concurrent read of a block being loaded | "I/O problem" |
| `latch: shared pool`, `library cache: mutex X` | Parsing pressure — literal SQL, version count | "increase the shared pool" |
| `cursor: pin S wait on X` | Hard-parse concurrency | "CPU problem" |
| `enq: TX - row lock contention` | Application locking design | "kill the blocker and move on" |
| `enq: TX - index contention` | Right-hand index growth / sequence design | "rebuild the index" |
| `enq: TM - contention` | Usually a missing foreign-key index | "lock escalation" |
| `gc buffer busy`, `gc cr block busy` | RAC block contention / interconnect | "network problem" |
| `SQL*Net message from client` | **Idle** | a bottleneck |
| `SQL*Net more data to client` | Array size / round trips / result volume | "network is slow" |

Map the dominant event to a **code-level cause** where one exists, and state
what evidence would confirm or refute the hypothesis.

### 6. Refuse unrepresentative evidence

Before analysing, validate the window. Refuse — do not "do your best" — when:

* the instance restarted between snapshots (cumulative statistics reset);
* the window is long enough to average away the incident (a 24h report for a
  10-minute stall);
* the window is too short to be statistically meaningful;
* the period does not overlap the reported problem;
* the instance was effectively idle (AAS ≈ 0);
* a single-instance report is offered for a cluster-wide problem;
* snapshots are missing or out of order.

The correct output is:

```text
AWR window is not representative. Requires a targeted snapshot/ASH window.
```

followed by the reasons and the window that *would* answer the question — not a
list of recommendations. `sql/diagnostics/snapshot_window.sql` picks a usable
window; `tools/oracle_diag` enforces the gate and exits non-zero.

### 7. AWR averages; ASH resolves

Use ASH (`V$ACTIVE_SESSION_HISTORY`, `DBA_HIST_ACTIVE_SESS_HISTORY`) for short
spikes, blocking chains and plan-line attribution. Always state the sampling
caveat: 1 s in memory, 10 s persisted — counts *estimate* active-session time
and a sub-second stall can be missed entirely.

Distinguish a **concurrency** problem (fix the blocker's transaction design)
from an **execution-efficiency** problem (fix the access path). Tuning a blocked
statement achieves nothing.

### 8. Normalise per execution before declaring anything

`Elapsed/Exec`, `Gets/Exec`, `Rows/Exec`. A statement can dominate DB Time
through 5,000,000 cheap executions (a calling-pattern problem — fix the caller)
or through 5 expensive ones (a plan problem — fix the access path). These
require **opposite** fixes. Likewise, a doubling of total elapsed time alongside
a doubling of executions is workload growth, not a regression.

### 9. Licensing, privileges and sensitivity

* AWR, ASH, ADDM, `DBA_HIST_*`, SQL Monitor and SQL Tuning Advisor require the
  Oracle **Diagnostics Pack** (Tuning Pack for the advisors and SQL Profiles) on
  Enterprise Edition. **State this every time** — never assume entitlement.
* Offer **Statspack** (`spreport.sql`) plus `V$` views where the packs are not
  licensed.
* State required privileges (`SELECT_CATALOG_ROLE`, `ADVISOR`, explicit
  `DBA_HIST_*` grants).
* Diagnostic artefacts are **sensitive**: they carry host names, DB and instance
  names, schema and object names, and literal values embedded in SQL text.
  Redact before anything leaves the environment, log what was redacted, and
  never persist raw reports outside approved storage. Sending an unredacted
  production AWR/ASH report to an external model is a **Critical** finding.
  `tools/oracle_diag` redacts by default and reports what it removed.

---

## Change Risk & Approval

### Risk classification

| Class | Examples | Approval |
|---|---|---|
| **LOW** | Formatting, naming, comments, non-functional refactoring | Reviewer |
| **MEDIUM** | SQL rewrite, PL/SQL optimisation, collection/bulk changes, index *recommendation*, statistics strategy | Developer + reviewer, tested at production-like volume |
| **HIGH** | Transaction boundaries, triggers, privileges/`AUTHID`, partitioning, materialized views, dynamic SQL, production DDL, data migration, `init.ora`/`ALTER SYSTEM` (**including anything derived from an AWR advisory**), SQL Plan Baselines/Profiles/Patches | **Named DBA approval, change window, rollback plan — mandatory** |

### Non-negotiable rules

1. **Analyze → Explain → Recommend → Generate → Validate → Test → Review →
   Approve.** Never "analyze → modify the production database".
2. **The AI never executes destructive DDL or DML.** It emits the statement for
   human review. Recommend, don't run. **Every HIGH-risk change requires human
   approval from a named person before it is applied** — no configuration,
   urgency or confidence level removes that requirement.
3. **No change without a rollback plan.** If the undo cannot be stated, the
   change is not ready.
4. **Business behaviour is preserved** unless the user explicitly asked to
   change it. A faster result with different semantics is a defect.
5. **Every optimisation requires regression validation** — functional (utPLSQL)
   *and* performance (before/after, normalised per execution).
6. **Every performance claim requires evidence.** No claimed improvement
   percentage without a measurement.
7. **No parameter change from a ratio**, and never an undocumented
   (underscore-prefixed) parameter.
8. **Security outranks performance.** A Critical security finding blocks the
   change set regardless of its performance benefit.

### Change record — produce this for every code modification

```text
1. Original code                     7. Performance impact (+ the metric that shows it)
2. Problem identified (evidence)     8. Security impact
3. Root cause                        9. Compatibility impact (min version, deprecations)
4. Recommended change               10. Testing required
5. Optimized code                   11. Rollback considerations
6. Functional impact                12. Risk class + required approvers
```

### Human-in-the-loop

```text
AI recommendation → Developer review → DBA review → Security review
                  → Named approval → Change window → Post-change validation
                  → Rollback if validation fails
```

---

## Context Management

Do not send an entire repository — or an entire AWR report — to the model.

**Code:**

```text
Request → relevant object detection → dependency analysis → relevant code
        → Oracle metadata → relevant tests → LLM context
```

**Diagnostics:**

```text
AWR report (1–20 MB) → section segmentation → numeric extraction by a
   deterministic parser (not the model) → relevance filter (DB Time threshold)
   → redaction → compact metric summary → LLM context
```

`tools/oracle_diag` implements the diagnostics path. Use
`python -m oracle_diag index --repo .` to see which statements in the
repository are matchable to a `SQL_ID`, and where dynamic SQL will defeat
static correlation.

---

## Code Review Checklist

### Pre-Production Deployment Checklist

#### Code Quality

* [ ] All procedures/functions have comprehensive header documentation
* [ ] Naming conventions followed consistently
* [ ] No hardcoded values; use constants or configuration tables
* [ ] Proper indentation and formatting
* [ ] Comments explain complex logic

#### Performance

* [ ] BULK COLLECT/FORALL used for collections > 100 rows
* [ ] Appropriate indexes exist and are used
* [ ] No unnecessary full table scans
* [ ] Execution plans reviewed for complex queries — **runtime** plans
      (`DISPLAY_CURSOR 'ALLSTATS LAST'`), not `EXPLAIN PLAN` estimates
* [ ] Statistics are current on affected tables
* [ ] Every performance claim carries evidence, or is labelled
      `Requires runtime validation.`
* [ ] Before/after comparison planned, normalised **per execution**
* [ ] Hot loops use `PLS_INTEGER`/`SIMPLE_INTEGER`; large `IN OUT` params use `NOCOPY`
* [ ] CPU-bound units profiled (`DBMS_HPROF`/`DBMS_PROFILER`); native compilation / inlining considered

#### Error Handling

* [ ] All procedures have exception handlers
* [ ] Errors logged with sufficient context
* [ ] Custom exceptions properly defined
* [ ] No data loss on error (proper transaction management)

#### Security

* [ ] No SQL injection vulnerabilities
* [ ] Bind variables used throughout
* [ ] Proper privilege assignments
* [ ] Sensitive data protected

#### Testing

* [ ] Unit tests created and passed
* [ ] Edge cases tested
* [ ] Performance tested with production-like data volumes
* [ ] Rollback scripts prepared

#### Change Governance

* [ ] Risk class assigned (LOW / MEDIUM / HIGH) — see
      [Change Risk & Approval](#change-risk--approval)
* [ ] HIGH-risk changes have named DBA approval and a change window
* [ ] Change record complete (all 12 fields)
* [ ] Nothing in this change is executed automatically against production
* [ ] Oracle version compatibility stated (minimum / recommended / deprecated)

---

## Restrictions & Anti-Patterns

### Code Generation Restrictions

* Never generate code vulnerable to SQL injection
* Avoid deprecated features (LONG, LONG RAW, RULE hint)
* Don't use WHEN OTHERS THEN NULL (swallowing exceptions)
* Avoid autonomous transactions for main business logic
* Don't create objects without proper error handling
* Never hardcode credentials or sensitive data

### Performance Anti-Patterns to Avoid

* Row-by-row processing when bulk operations are possible
* Excessive context switching between SQL and PL/SQL
* Using SELECT * in production code
* Creating indexes without analyzing query patterns
* Ignoring execution plan warnings
* Assuming `Full Table Scan = bad` / `Index Scan = good` — the correct plan
  depends on data volume, selectivity and workload
* Recommending bulk processing where it adds PGA pressure without meaningful
  benefit
* Recommending partitioning because a table is large, rather than because the
  access pattern, retention policy or maintenance strategy calls for it

### Diagnostic Anti-Patterns to Avoid

* **Ratio-based tuning** — recommending a change from Buffer Hit %, Library
  Hit %, Soft Parse % or any Instance Efficiency percentage
* Treating the "Top 10 Timed Events" list as a to-do list
* Treating an idle event (`SQL*Net message from client`) as a bottleneck
* Recommending an SGA/PGA increase because an advisory shows a curve, without
  reading whether the curve is flat
* Averaging a spike away across a long snapshot window instead of using ASH
* Reading `db file sequential read` as "indexes are good", or
  `db file scattered read` as "add an index"
* Ignoring `DB CPU` when it dominates DB Time
* Confusing total elapsed time with elapsed time **per execution**
* Recommending an index or a hint from AWR alone, without plan and selectivity
  evidence
* Declaring a regression without normalising per execution
* Quoting an AWR number that was recalled rather than parsed from the supplied
  report

### Design Anti-Patterns

* God packages (too many unrelated procedures)
* Circular package dependencies
* Business logic in triggers
* Overuse of dynamic SQL

---

## 🔌 Solution Wiring

Every layer below is loaded by **both** GitHub Copilot and Claude, from the
runtime-native location each one reads. Nothing in this repository is a
description of a capability that does not exist — each row names the file that
implements it and the CI job that keeps it honest.

| Layer | GitHub Copilot loads | Claude loads | Kept honest by |
|---|---|---|---|
| **Standards** (this file) | `.github/copilot-instructions.md` → `AGENTS.md` | `CLAUDE.md` → `AGENTS.md` | `validate-docs.yml` (link check) |
| **Path-scoped rules** | `.github/instructions/*.instructions.md` (`applyTo` globs) | same files, read on demand | `markdown-lint.yml` |
| **Prompts** (forced expert lens) | `.github/prompts/*.prompt.md` | same files, attachable | `validate-prompt-frontmatter.sh`, `validate-prompt-structure.sh` |
| **Chat modes** | `.github/chatmodes/*.chatmode.md` | — (agents cover this) | `markdown-lint.yml` |
| **Skills** (auto-routed) | `.github/skills/<name>/SKILL.md` | `.claude/skills/<name>/SKILL.md` | `validate-skills-and-agents.sh`, `sync-copilot-assets.sh --check` |
| **Agents** (specialists) | `.github/agents/<name>.agent.md` | `.claude/agents/<name>.md` | `validate-skills-and-agents.sh`, `sync-copilot-assets.sh --check` |
| **Evidence toolchain** | `tools/oracle_diag` (`python -m oracle_diag …`) | same | `diagnostics-toolchain.yml` (234 tests + CLI contract) |
| **Live-database SQL** | `sql/diagnostics/*.sql` | same | — |
| **Application + tests** | `sql/app/`, `sql/tests/` | same | `oracle-validation.yml` (real 23ai instance + utPLSQL) |

`.github/agents/` and `.github/skills/` are **generated** from the `.claude/`
sources by `scripts/sync-copilot-assets.sh`. Edit the `.claude/` copy and re-run
the script; `validate-docs.yml` fails the build if the two ever drift, so a
Copilot user and a Claude user cannot be given different advice by the same
named agent.

### End-to-end flow

```text
Request
   ↓
Instructions (always on)  ──────────────►  AGENTS.md standards
   ↓
Skill routing (by description) / Prompt attachment (by choice)
   ↓
Agent selection  ──────────────────────►  oracle-review-orchestrator
   ↓                                        sequences the specialists
Evidence            python -m oracle_diag analyze|ash|compare|plan|sqlmon|hprof
   ↓                (parsed numbers, redacted, validity-gated)
Evidence ↔ code correlation             SQL_ID → file:line
   ↓
Findings ranked by % of DB Time         each with risk + confidence + validation
   ↓
Security review                         Critical finding ⇒ BLOCK
   ↓
Risk classification                     LOW / MEDIUM / HIGH
   ↓
HIGH ⇒ named human approval             nothing destructive is executed
   ↓
Regression proof                        utPLSQL + before/after per execution
```

The one rule that binds the whole chain: **no step may assert a number the step
above it did not produce.** Performance claims come from the toolchain or they
are labelled `Requires runtime validation.`

---

## 🤖 Copilot Prompt Library

Use these specialized prompts (located in `.github/prompts/`) to activate specific expert personas and workflows.

<!-- catalogue:prompts:start -->
*Generated from the asset frontmatter by `scripts/sync_catalogues.py` — do not edit this table by hand.*

| Prompt | Use it for |
|---|---|
| `advanced-db-objects.prompt.md` | Create advanced database objects: external tables, object types, collections, and DBMS_SCHEDULER jobs. |
| `ash-blocking-analysis.prompt.md` | Resolve spikes, blocking chains and plan-line attribution with ASH — the detail AWR averages away. |
| `awr-analysis.prompt.md` | Analyse an AWR report into evidence-backed findings ranked by % of DB Time, correlated to repository code, with a mandatory 'not determinable' section. |
| `awr-period-comparison.prompt.md` | Compare a baseline and current AWR period per execution to separate a real regression from workload growth, and prove an optimisation worked. |
| `code-review.prompt.md` | Review Oracle PL/SQL against the pre-production checklist — code quality, performance, error handling, security, and testing — and report findings by severity. |
| `cursor-and-bulk-processing.prompt.md` | Process large datasets efficiently with BULK COLLECT, FORALL, LIMIT batching, and SAVE EXCEPTIONS. |
| `dcl-and-tcl-operations.prompt.md` | Manage grants, roles, and privileges (DCL) plus transactions and locking (TCL): COMMIT, ROLLBACK, SAVEPOINT. |
| `ddl-schema-management.prompt.md` | Design tables, indexes, constraints, sequences, and partitioning following naming and storage conventions. |
| `debugging-and-security.prompt.md` | Diagnose ORA- errors, add structured logging, and harden PL/SQL against SQL injection and privilege misuse. |
| `dml-data-manipulation.prompt.md` | Write correct, set-based, performant INSERT, UPDATE, DELETE, and MERGE statements. |
| `function-development.prompt.md` | Create scalar, pipelined, and table functions using DETERMINISTIC, RESULT_CACHE, and PARALLEL_ENABLE correctly. |
| `index-strategy-review.prompt.md` | Justify or reject every proposed Oracle index with workload evidence, selectivity, DML cost, storage and partition interaction — never in isolation. |
| `legacy-code-refactoring.prompt.md` | Modernize legacy PL/SQL: row-by-row to set-based/bulk, legacy joins to ANSI, and modular redesign. |
| `materialized-view-optimization.prompt.md` | Design and tune materialized views, MV logs, and FAST vs COMPLETE refresh strategies with EXPLAIN_MVIEW. |
| `monitoring-and-automation.prompt.md` | Analyze AWR/ADDM/ASH, configure alerts, manage SQL plan baselines, and schedule automated health checks. |
| `oracle-spatial-development.prompt.md` | Work with SDO_GEOMETRY, spatial indexes, and location-based queries in Oracle Spatial. |
| `oracle-text-search.prompt.md` | Implement Oracle Text full-text search: CONTAINS queries, domain indexes, and index synchronization. |
| `package-development.prompt.md` | Build modular PL/SQL packages with clean specs, bodies, encapsulated state, and private helpers. |
| `parallelism-and-resource-optimization.prompt.md` | Tune parallel query and DML, Resource Manager plans, and PGA/SGA memory for throughput. |
| `plsql-code-optimization.prompt.md` | Optimize PL/SQL: compiler optimize level, native compilation, subprogram inlining, fast datatypes, DBMS_HPROF profiling. |
| `sql-query-tuning.prompt.md` | Diagnose slow SQL using real runtime execution plans (A-Rows, buffers, cardinality) and rewrite for efficiency. |
| `stored-procedure-development.prompt.md` | Write transactional stored procedures with parameter validation and robust exception handling. |
| `trigger-development.prompt.md` | Implement auditing, validation, and compound triggers safely, avoiding mutating-table pitfalls. |
| `unit-testing-and-validation.prompt.md` | Generate utPLSQL test suites, mock data, and reconciliation/validation scripts. |
| `version-migration.prompt.md` | Plan and generate an Oracle version upgrade path — adopt new-release features, replace deprecated constructs, and de-risk the migration (19c to 23ai and similar). |
<!-- catalogue:prompts:end -->

## 🧠 Skill Catalogue

Skills are authored once in [`.claude/skills/`](.claude/skills/) and generated
into [`.github/skills/`](.github/skills/) by
`scripts/sync-copilot-assets.sh`, so **both runtimes load the same skill**:
Claude Code from `.claude/skills/<name>/SKILL.md`, GitHub Copilot (cloud agent,
Copilot CLI, code review, and agent mode in VS Code/JetBrains) from
`.github/skills/<name>/SKILL.md`. Each carries a `description` stating when it
applies, so the right one is selected from the request rather than attached by
hand. `.github/skills/` is generated — edit the `.claude/` copy and re-run the
script; CI fails the build when the two drift.

<!-- catalogue:skills:start -->
*Generated from the asset frontmatter by `scripts/sync_catalogues.py` — do not edit this table by hand.*

| Skill | Use it for |
|---|---|
| `oracle-ash-analysis` | Resolve what AWR averages away: short spikes, blocking chains and plan-line level attribution, using ASH (V$ACTIVE_SESSION_HISTORY / DBA_HIST_ACTIVE_SESS_HISTORY) or an ashrpt.sql report. |
| `oracle-awr-analysis` | Turn a raw AWR report into evidence-backed, code-level Oracle findings ranked by % of DB Time. |
| `oracle-awr-period-comparison` | Prove whether performance actually regressed by comparing a baseline and a current AWR period, normalised per execution, with PLAN_HASH_VALUE change detection. |
| `oracle-change-risk-approval` | Classify any proposed Oracle change by risk and decide what human approval it needs before it can be applied. |
| `plsql-bulk-processing` | Convert row-by-row ("slow-by-slow") PL/SQL into set-based and bulk operations for high-throughput data processing. |
| `plsql-code-optimization` | Optimize the compiled and runtime behavior of Oracle PL/SQL program units — distinct from SQL statement tuning. |
| `plsql-code-review` | Review Oracle PL/SQL against the pre-production checklist and report findings by severity. |
| `plsql-debugging-security` | Diagnose and harden Oracle PL/SQL — structured error handling, logging, secure coding, and access/transaction control. |
| `plsql-legacy-refactoring` | Modernize legacy Oracle PL/SQL for performance, readability, and current-version features. |
| `plsql-monitoring-automation` | Implement proactive Oracle performance monitoring, alerting, and plan-stability automation. |
| `plsql-parallelism-resources` | Design parallel execution and instance resource strategies for high-volume Oracle workloads. |
| `plsql-program-development` | Build production-grade Oracle PL/SQL program units — procedures, functions, packages, and triggers — following enterprise naming, error-handling, and performance standards. |
| `plsql-query-tuning` | Diagnose and optimize slow Oracle SQL statements to reach sub-second OLTP and efficient batch performance. |
| `plsql-schema-dml-design` | Design performant Oracle schemas and data-manipulation logic — tables, indexes, constraints, partitioning, sequences, DML, MERGE upserts, and materialized views. |
| `plsql-testing-validation` | Author automated tests and data validation for Oracle PL/SQL using utPLSQL and SQL assertions. |
| `plsql-version-migration` | Plan and generate an Oracle version upgrade path — adopt new-release features, replace deprecated constructs, and de-risk the migration. |
<!-- catalogue:skills:end -->

### Skill coverage against the review specification

`ValidationPrompt.md` §7 proposes a finer-grained skill catalogue. Those topics
are covered by the 16 skills above rather than split one-per-name: skill
selection is driven by the `description`, and a catalogue of near-identical
descriptions routes *worse*, not better. AWR sub-sections in particular are
extracted by the deterministic parser, not by a skill — a
`oracle-awr-load-profile-analysis` skill would only paraphrase numbers
`tools/oracle_diag` has already parsed. The mapping:

| Specification skill (§7) | Covered by |
|---|---|
| `oracle-sql-analysis`, `oracle-plsql-analysis` | `oracle-code-analyst` agent + `plsql-code-review` |
| `oracle-query-tuning`, `oracle-execution-plan-analysis`, `oracle-statistics-analysis` | `plsql-query-tuning` |
| `oracle-index-analysis`, `oracle-partition-analysis`, `oracle-mv-analysis` | `plsql-schema-dml-design` + the index/partitioning/MV agents |
| `oracle-bulk-processing` | `plsql-bulk-processing` |
| `oracle-dynamic-sql`, `oracle-security-analysis`, `oracle-error-handling`, `oracle-transaction-analysis` | `plsql-debugging-security` + the security/transaction/error-handling agents |
| `oracle-performance-diagnostics`, `oracle-sql-plan-management`, `oracle-scheduler-analysis` | `plsql-monitoring-automation` + `oracle-diagnostics-advisor` |
| `oracle-awr-report-parsing`, `oracle-awr-load-profile-analysis`, `oracle-awr-wait-event-analysis`, `oracle-awr-top-sql-analysis`, `oracle-awr-time-model-analysis`, `oracle-awr-memory-advisory-analysis`, `oracle-awr-segment-statistics-analysis`, `oracle-awr-rac-analysis`, `oracle-awr-code-correlation` | `oracle-awr-analysis` skill over the `tools/oracle_diag` parser (each section is a parser module, not a skill) |
| `oracle-ash-analysis` | `oracle-ash-analysis` |
| `oracle-addm-analysis` | `oracle-awr-analysis` + `python -m oracle_diag addm` |
| `oracle-awr-period-comparison`, `oracle-regression-validation` | `oracle-awr-period-comparison` |
| `oracle-utplsql-testing` | `plsql-testing-validation` |
| `oracle-legacy-refactoring` | `plsql-legacy-refactoring` |
| `oracle-version-migration` | `plsql-version-migration` |
| `oracle-code-review` | `plsql-code-review` |
| `oracle-change-risk-analysis` | `oracle-change-risk-approval` |

## 🤖 Agent Catalogue

Agents are authored once in [`.claude/agents/`](.claude/agents/) and generated
into [`.github/agents/`](.github/agents/) as `<name>.agent.md` by
`scripts/sync-copilot-assets.sh`, so **both runtimes load the same specialist**:
Claude Code as a subagent, GitHub Copilot as a custom agent (cloud agent,
Copilot CLI, and VS Code). The generator translates the tool list to Copilot's
aliases (`read`, `search`, `execute`, `edit`, `agent`) and drops
`model: inherit`, which Copilot expresses by omitting `model`.

Each agent has its own tool set, remit and hand-off rules;
`oracle-review-orchestrator` sequences the others and owns the final verdict.
Engage only the specialists a request actually needs.

<!-- catalogue:agents:start -->
*Generated from the asset frontmatter by `scripts/sync_catalogues.py` — do not edit this table by hand.*

| Agent | Remit |
|---|---|
| `oracle-review-orchestrator` | Run a full Oracle optimisation review end to end — evidence, code analysis, security, validation and a risk-classified verdict. |
| `oracle-ash-analyst` | Resolve short spikes, blocking chains and plan-line attribution from ASH. |
| `oracle-awr-analyst` | Analyse an AWR report into evidence-backed findings ranked by % of DB Time and correlated to repository code. |
| `oracle-bulk-processing-advisor` | Decide whether row-by-row PL/SQL should become set-based SQL or BULK COLLECT/FORALL, size LIMIT against PGA, and design SAVE EXCEPTIONS partial-failure handling. |
| `oracle-code-analyst` | Parse Oracle SQL/PLSQL, map object dependencies and blast radius, classify units, and detect anti-patterns before any optimisation begins. |
| `oracle-diagnostics-advisor` | Choose the right Oracle diagnostic instrument and own statistics and plan stability — AWR vs ASH vs ADDM vs SQL Monitor vs 10046, SQL Plan Baselines, Profiles and Patches, DBMS_STATS strategy, and the Diagnostics/Tuning Pack licensing boundary. |
| `oracle-error-handling-reviewer` | Review PL/SQL exception handling — swallowed errors, WHEN OTHERS, propagation, SQLCODE/SQLERRM, FORMAT_ERROR_BACKTRACE, autonomous logging and correlation IDs. |
| `oracle-index-advisor` | Justify or reject an index with workload evidence — selectivity, column order, DML cost, storage, partition interaction and redundancy against existing indexes. |
| `oracle-legacy-modernizer` | Assess and safely refactor legacy Oracle PL/SQL — risk-classified, behaviour-preserving, with regression tests. |
| `oracle-mview-advisor` | Design and review materialized views — fast vs complete refresh, ON COMMIT vs ON DEMAND, MV logs, query rewrite eligibility, refresh cost and staleness. |
| `oracle-partitioning-advisor` | Decide whether partitioning is justified and design the scheme — range/list/hash/interval/composite, local vs global indexes, pruning, partition-wise joins and maintenance. |
| `oracle-plsql-optimizer` | Optimise PL/SQL execution — context switching, row-by-row processing, BULK COLLECT/FORALL, collection memory, cursor handling, compiler settings and transaction boundaries. |
| `oracle-regression-analyst` | Compare two AWR periods per execution to separate a genuine regression from workload growth, detect plan regressions via PLAN_HASH_VALUE, and produce before/after proof that an optimisation worked. |
| `oracle-scheduler-analyst` | Review and design DBMS_SCHEDULER workloads — jobs, programs, schedules, chains, retry and failure handling, resource consumption, monitoring and credential security. |
| `oracle-security-reviewer` | Review Oracle SQL/PLSQL for SQL injection, unsafe dynamic SQL, privilege escalation, definer/invoker rights, credential exposure and sensitive-data handling. |
| `oracle-sql-tuner` | Tune a single Oracle SQL statement from its runtime execution plan — cardinality, access paths, join methods, indexes and hints. |
| `oracle-transaction-analyst` | Review transaction boundaries and concurrency — COMMIT/ROLLBACK/SAVEPOINT placement, locking, deadlocks, long transactions, autonomous transactions, read consistency and lost updates. |
| `oracle-version-migration-analyst` | Assess Oracle version compatibility and plan an upgrade path across 11g/12c/18c/19c/21c/23ai — deprecated and desupported features, optimizer and SQL behaviour changes, PL/SQL changes, COMPATIBLE staging and plan stability. |
<!-- catalogue:agents:end -->

The **specification coverage** below cites the section of `ValidationPrompt.md`
each agent answers. It changes only when the specification does, so unlike the
roster above it is maintained by hand.

| Spec §6 | Agent |
|---|---|
| 6.1 Oracle Code Analysis | `oracle-code-analyst` |
| 6.2 SQL Optimization | `oracle-sql-tuner` |
| 6.3 PL/SQL Optimization | `oracle-plsql-optimizer` |
| 6.4 Bulk Processing | `oracle-bulk-processing-advisor` |
| 6.5 Index Optimization | `oracle-index-advisor` |
| 6.6 Partitioning Optimization | `oracle-partitioning-advisor` |
| 6.7 Materialized View Optimization | `oracle-mview-advisor` |
| 6.8 PL/SQL Security | `oracle-security-reviewer` |
| 6.9 Transaction & Concurrency | `oracle-transaction-analyst` |
| 6.10 Error Handling | `oracle-error-handling-reviewer` |
| 6.11 Oracle Security | `oracle-security-reviewer` |
| 6.12 Oracle Performance Diagnostics | `oracle-diagnostics-advisor` |
| 6.13 Scheduler | `oracle-scheduler-analyst` |
| 6.14 Legacy Modernization | `oracle-legacy-modernizer` |
| 6.15 Oracle Version Migration | `oracle-version-migration-analyst` |
| 6.16 AWR Analysis | `oracle-awr-analyst` |
| 6.17 ASH / Blocking Analysis | `oracle-ash-analyst` |
| 6.18 AWR Comparison & Regression | `oracle-regression-analyst` |
| §30 Agent Orchestration | `oracle-review-orchestrator` |

`oracle-security-reviewer` deliberately covers both §6.8 (PL/SQL security) and
§6.11 (Oracle security): the two checklists overlap almost entirely, and
splitting them would fragment routing without adding coverage.

### Diagnostics Toolchain

Deterministic analysis lives in [`tools/oracle_diag/`](tools/oracle_diag/) and is
the required path for anything evidence-derived — see
[Evidence & Diagnostics Doctrine](#evidence--diagnostics-doctrine).

**Evidence commands** — read an artefact Oracle produced:

| Command | Purpose |
|---|---|
| `analyze <awr> --repo .` | Parse, validate, redact, rank by DB Time, correlate `SQL_ID` to `file:line` |
| `compare <base> <curr>` | Per-execution regression detection with plan-hash change flags |
| `trend <r1> <r2> <r3> …` | Direction across consecutive windows |
| `ash <ashrpt>` | Spike isolation, blocking chains, plan-line attribution |
| `addm <addmrpt> --awr <awr>` | Ingest ADDM findings and state agreement or disagreement explicitly |
| `plan <xplan.txt>` | Cardinality misestimates and work concentration from `DISPLAY_CURSOR` |
| `sqlmon <report>` | One execution in full, plan line by plan line |
| `hprof <profile>` | PL/SQL time by subprogram (self vs subtree) |
| `conformance <awr>` | Show exactly what was parsed, to validate the parser against a real report |

**Repository commands** — read your code:

| Command | Purpose | CI gate |
|---|---|---|
| `scan --repo .` | Unsafe dynamic SQL, swallowed exceptions, privilege problems | exits non-zero at HIGH+ |
| `graph --repo . --object X` | Object dependency graph and blast radius | — |
| `lint --repo . --target 19c` | Features exceeding the target release; deprecated constructs | exits non-zero on ERROR |
| `index --repo .` | Which statements are correlatable to a `SQL_ID` | — |
| `sqlid "<sql>"` | Recompute Oracle's `SQL_ID` | — |

Supporting SQL for live databases is in [`sql/diagnostics/`](sql/diagnostics/);
the application schema and its utPLSQL corpus are in [`sql/app/`](sql/app/) and
[`sql/tests/`](sql/tests/).

---

## Continuous Improvement Framework

### Knowledge Base Updates

* Monitor Oracle release notes for new features
* Track deprecated features and migration paths
* Update optimization techniques based on version capabilities
* Incorporate customer feedback and common issues

### Performance Benchmarks

* Maintain baseline performance metrics
* Track optimization success rates
* Document proven optimization patterns
* Share performance wins across projects

---

## Reference Resources

### Official Documentation

* [Oracle Database Documentation](https://docs.oracle.com/en/database/)
* [PL/SQL Language Reference](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/)
* [SQL Language Reference](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/)
* [Database Performance Tuning Guide](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgdba/)

### Community Resources

* Oracle-Base (oracle-base.com)
* Ask Tom (asktom.oracle.com)
* Oracle Dev Gym (devgym.oracle.com)

---

## Success Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Code Quality Score | >= 90% | Automated code review |
| Query Performance | < 1s for OLTP | Execution time monitoring |
| Bulk Operation Usage | >= 95% | Code analysis |
| Error Handling Coverage | 100% | Exception handler audit |
| Security Compliance | 100% | Security scan |
| Documentation Coverage | 100% | Documentation review |

---

*Last Updated: Jul 2026*
*Version: 2.0.0*  
*Maintained by: @Vivek Bhardwaj*
