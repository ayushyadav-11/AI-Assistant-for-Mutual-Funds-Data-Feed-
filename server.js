#!/usr/bin/env node

/**
 * MySQL MCP Server - Production Ready
 * 
 * This server allows Antigravity to interact with your MySQL database
 * using natural language queries. It provides comprehensive database introspection,
 * schema analysis, and data retrieval capabilities.
 * 
 * Features:
 * - List all tables with statistics
 * - Describe table schemas with relationships
 * - Query data using natural language
 * - Analyze complete database structure
 * - View sample data from tables
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
    CallToolRequestSchema,
    ListResourcesRequestSchema,
    ListToolsRequestSchema,
    ReadResourceRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import mysql from 'mysql2/promise';
import dotenv from 'dotenv';

// Load environment variables
dotenv.config();

// MySQL connection pool
const pool = mysql.createPool({
    host: process.env.MYSQL_HOST || 'localhost',
    port: parseInt(process.env.MYSQL_PORT || '3306'),
    database: process.env.MYSQL_DATABASE,
    user: process.env.MYSQL_USER,
    password: process.env.MYSQL_PASSWORD,
    waitForConnections: true,
    connectionLimit: 10,
    queueLimit: 0,
});

// Test connection on startup
(async () => {
    try {
        const connection = await pool.getConnection();
        console.error('✅ Successfully connected to MySQL database:', process.env.MYSQL_DATABASE);
        console.error('✅ MCP Server is ready to accept requests from Antigravity');
        connection.release();
    } catch (err) {
        console.error('❌ Error connecting to MySQL:', err.message);
        console.error('Please check your database credentials in .env file');
    }
})();

// Create MCP server
const server = new Server(
    {
        name: 'mysql-mcp-final',
        version: '1.0.0',
    },
    {
        capabilities: {
            resources: {},
            tools: {},
        },
    }
);

// ============================================================================
// HELPER FUNCTIONS - Database Queries
// ============================================================================

/**
 * Get all tables in the database
 */
async function getAllTables() {
    const [rows] = await pool.query(`
        SELECT 
            TABLE_SCHEMA as table_schema,
            TABLE_NAME as table_name,
            TABLE_TYPE as table_type,
            ENGINE as engine,
            TABLE_ROWS as row_count,
            ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 2) as size_mb
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = ?
        ORDER BY TABLE_NAME
    `, [process.env.MYSQL_DATABASE]);
    return rows;
}

/**
 * Get detailed schema information for a table
 */
async function getTableSchema(tableName) {
    const [rows] = await pool.query(`
        SELECT 
            COLUMN_NAME as column_name,
            DATA_TYPE as data_type,
            CHARACTER_MAXIMUM_LENGTH as max_length,
            IS_NULLABLE as is_nullable,
            COLUMN_DEFAULT as column_default,
            COLUMN_KEY as key_type,
            EXTRA as extra,
            COLUMN_COMMENT as column_comment
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
        ORDER BY ORDINAL_POSITION
    `, [process.env.MYSQL_DATABASE, tableName]);
    return rows;
}

/**
 * Get table description/comment
 */
async function getTableDescription(tableName) {
    const [rows] = await pool.query(`
        SELECT TABLE_COMMENT as table_comment
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
    `, [process.env.MYSQL_DATABASE, tableName]);
    return rows[0]?.table_comment || 'No description available';
}

/**
 * Get sample data from a table
 */
async function getSampleData(tableName, limit = 5) {
    const [rows] = await pool.query(`SELECT * FROM ?? LIMIT ?`, [tableName, limit]);
    return rows;
}

/**
 * Get table statistics (size, row count, etc.)
 */
async function getTableStats(tableName) {
    const [rows] = await pool.query(`
        SELECT 
            TABLE_SCHEMA as table_schema,
            TABLE_NAME as table_name,
            ENGINE as engine,
            TABLE_ROWS as row_count,
            ROUND((DATA_LENGTH) / 1024 / 1024, 2) as data_size_mb,
            ROUND((INDEX_LENGTH) / 1024 / 1024, 2) as index_size_mb,
            ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 2) as total_size_mb,
            CREATE_TIME as created_at,
            UPDATE_TIME as updated_at
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
    `, [process.env.MYSQL_DATABASE, tableName]);
    return rows[0];
}

/**
 * Get table relationships (foreign keys)
 */
async function getTableRelationships(tableName) {
    const [rows] = await pool.query(`
        SELECT 
            CONSTRAINT_NAME as constraint_name,
            TABLE_NAME as table_name,
            COLUMN_NAME as column_name,
            REFERENCED_TABLE_NAME as foreign_table_name,
            REFERENCED_COLUMN_NAME as foreign_column_name,
            UPDATE_RULE as update_rule,
            DELETE_RULE as delete_rule
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = ? 
        AND (TABLE_NAME = ? OR REFERENCED_TABLE_NAME = ?)
        AND REFERENCED_TABLE_NAME IS NOT NULL
    `, [process.env.MYSQL_DATABASE, tableName, tableName]);
    return rows;
}

/**
 * Get table indexes
 */
async function getTableIndexes(tableName) {
    const [rows] = await pool.query(`
        SELECT 
            INDEX_NAME as index_name,
            COLUMN_NAME as column_name,
            NON_UNIQUE as non_unique,
            SEQ_IN_INDEX as sequence,
            INDEX_TYPE as index_type
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
        ORDER BY INDEX_NAME, SEQ_IN_INDEX
    `, [process.env.MYSQL_DATABASE, tableName]);
    return rows;
}

// ============================================================================
// MCP PROTOCOL HANDLERS
// ============================================================================

/**
 * List available resources (database overview and individual tables)
 */
server.setRequestHandler(ListResourcesRequestSchema, async () => {
    const tables = await getAllTables();

    const resources = tables.map(table => ({
        uri: `mysql://${table.table_schema}/${table.table_name}`,
        mimeType: 'application/json',
        name: `${table.table_schema}.${table.table_name}`,
        description: `MySQL table: ${table.table_schema}.${table.table_name}`,
    }));

    // Add database overview resource
    resources.unshift({
        uri: 'mysql://database/overview',
        mimeType: 'application/json',
        name: 'Database Overview',
        description: 'Complete overview of the database including all tables and schemas',
    });

    return { resources };
});

/**
 * Read resource content (database overview or specific table)
 */
server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
    const uri = request.params.uri;

    // Handle database overview
    if (uri === 'mysql://database/overview') {
        const tables = await getAllTables();
        const overview = {
            database: process.env.MYSQL_DATABASE,
            host: process.env.MYSQL_HOST,
            port: process.env.MYSQL_PORT,
            total_tables: tables.length,
            tables: [],
        };

        for (const table of tables) {
            const description = await getTableDescription(table.table_name);

            overview.tables.push({
                name: table.table_name,
                description: description,
                row_count: table.row_count || 0,
                size_mb: table.size_mb || 0,
                engine: table.engine,
            });
        }

        return {
            contents: [
                {
                    uri,
                    mimeType: 'application/json',
                    text: JSON.stringify(overview, null, 2),
                },
            ],
        };
    }

    // Handle individual table
    const match = uri.match(/^mysql:\/\/([^\/]+)\/(.+)$/);
    if (!match) {
        throw new Error('Invalid resource URI');
    }

    const [, schemaName, tableName] = match;

    const schema = await getTableSchema(tableName);
    const description = await getTableDescription(tableName);
    const stats = await getTableStats(tableName);
    const relationships = await getTableRelationships(tableName);
    const indexes = await getTableIndexes(tableName);
    const sampleData = await getSampleData(tableName, 5);

    const tableInfo = {
        table: `${schemaName}.${tableName}`,
        description: description,
        statistics: stats,
        columns: schema,
        relationships: relationships,
        indexes: indexes,
        sample_data: sampleData,
    };

    return {
        contents: [
            {
                uri,
                mimeType: 'application/json',
                text: JSON.stringify(tableInfo, null, 2),
            },
        ],
    };
});

/**
 * List available tools
 */
server.setRequestHandler(ListToolsRequestSchema, async () => {
    return {
        tools: [
            {
                name: 'list_tables',
                description: 'List all tables in the database with basic information including row counts and sizes',
                inputSchema: {
                    type: 'object',
                    properties: {},
                },
            },
            {
                name: 'describe_table',
                description: 'Get detailed information about a specific table including schema, relationships, indexes, and sample data',
                inputSchema: {
                    type: 'object',
                    properties: {
                        table_name: {
                            type: 'string',
                            description: 'Name of the table to describe',
                        },
                    },
                    required: ['table_name'],
                },
            },
            {
                name: 'get_table_data',
                description: 'Get sample data from a table with optional row limit',
                inputSchema: {
                    type: 'object',
                    properties: {
                        table_name: {
                            type: 'string',
                            description: 'Name of the table',
                        },
                        limit: {
                            type: 'number',
                            description: 'Number of rows to return (default: 10, max: 100)',
                            default: 10,
                        },
                    },
                    required: ['table_name'],
                },
            },
            {
                name: 'query_database',
                description: 'Execute a SELECT query on the database. Only SELECT queries are allowed for security.',
                inputSchema: {
                    type: 'object',
                    properties: {
                        query: {
                            type: 'string',
                            description: 'The SQL SELECT query to execute',
                        },
                    },
                    required: ['query'],
                },
            },
            {
                name: 'analyze_schema',
                description: 'Get a comprehensive analysis of the entire database schema including all tables, relationships, and statistics',
                inputSchema: {
                    type: 'object',
                    properties: {},
                },
            },
        ],
    };
});

/**
 * Handle tool calls
 */
server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const { name, arguments: args } = request.params;

    try {
        switch (name) {
            case 'list_tables': {
                const tables = await getAllTables();

                const tableList = await Promise.all(
                    tables.map(async (table) => {
                        const description = await getTableDescription(table.table_name);

                        return {
                            name: table.table_name,
                            description: description,
                            row_count: table.row_count || 0,
                            size_mb: table.size_mb || 0,
                            engine: table.engine,
                        };
                    })
                );

                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify({ tables: tableList, total: tableList.length }, null, 2),
                        },
                    ],
                };
            }

            case 'describe_table': {
                const { table_name } = args;

                const schema = await getTableSchema(table_name);
                const description = await getTableDescription(table_name);
                const stats = await getTableStats(table_name);
                const relationships = await getTableRelationships(table_name);
                const indexes = await getTableIndexes(table_name);
                const sampleData = await getSampleData(table_name, 5);

                const tableInfo = {
                    table: table_name,
                    description: description,
                    statistics: stats,
                    columns: schema,
                    relationships: relationships,
                    indexes: indexes,
                    sample_data: sampleData,
                };

                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify(tableInfo, null, 2),
                        },
                    ],
                };
            }

            case 'get_table_data': {
                const { table_name, limit = 10 } = args;

                // Limit max rows to 100 for safety
                const safeLimit = Math.min(limit, 100);

                const data = await getSampleData(table_name, safeLimit);
                const stats = await getTableStats(table_name);

                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify({
                                table: table_name,
                                total_rows: stats?.row_count || 0,
                                returned_rows: data.length,
                                data: data,
                            }, null, 2),
                        },
                    ],
                };
            }

            case 'query_database': {
                const { query } = args;

                // Security: Only allow SELECT queries
                if (!query.trim().toUpperCase().startsWith('SELECT')) {
                    throw new Error('Only SELECT queries are allowed for security reasons');
                }

                const [rows, fields] = await pool.query(query);

                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify({
                                rows: rows,
                                row_count: rows.length,
                                fields: fields.map(f => ({ name: f.name, type: f.type })),
                            }, null, 2),
                        },
                    ],
                };
            }

            case 'analyze_schema': {
                const tables = await getAllTables();

                const analysis = {
                    database: process.env.MYSQL_DATABASE,
                    total_tables: tables.length,
                    tables: [],
                };

                for (const table of tables) {
                    const schema = await getTableSchema(table.table_name);
                    const description = await getTableDescription(table.table_name);
                    const relationships = await getTableRelationships(table.table_name);

                    analysis.tables.push({
                        name: table.table_name,
                        description: description,
                        columns: schema.length,
                        row_count: table.row_count || 0,
                        size_mb: table.size_mb || 0,
                        engine: table.engine,
                        relationships: relationships.length,
                        primary_keys: schema.filter(c => c.key_type === 'PRI').map(c => c.column_name),
                        foreign_keys: relationships.filter(r => r.table_name === table.table_name).map(r => ({
                            column: r.column_name,
                            references: `${r.foreign_table_name}.${r.foreign_column_name}`,
                        })),
                    });
                }

                return {
                    content: [
                        {
                            type: 'text',
                            text: JSON.stringify(analysis, null, 2),
                        },
                    ],
                };
            }

            default:
                throw new Error(`Unknown tool: ${name}`);
        }
    } catch (error) {
        return {
            content: [
                {
                    type: 'text',
                    text: `Error: ${error.message}`,
                },
            ],
            isError: true,
        };
    }
});

// ============================================================================
// START SERVER
// ============================================================================

async function main() {
    const transport = new StdioServerTransport();
    await server.connect(transport);
    console.error('🚀 MySQL MCP Server running on stdio');
    console.error('📡 Ready to receive requests from Antigravity');
}

main().catch((error) => {
    console.error('💥 Fatal error:', error);
    process.exit(1);
});
