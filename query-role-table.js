#!/usr/bin/env node

/**
 * Query Role Table Script
 * 
 * This script retrieves all data from the 'role' table
 */

import mysql from 'mysql2/promise';
import dotenv from 'dotenv';

// Load environment variables
dotenv.config();

async function queryRoleTable() {
    console.log('🔍 Querying role table...\n');

    let connection;

    try {
        // Create connection
        connection = await mysql.createConnection({
            host: process.env.MYSQL_HOST || 'localhost',
            port: parseInt(process.env.MYSQL_PORT || '3306'),
            database: process.env.MYSQL_DATABASE,
            user: process.env.MYSQL_USER,
            password: process.env.MYSQL_PASSWORD,
        });

        console.log('✅ Connected to MySQL database\n');

        // First, check if the role table exists
        const [tableCheck] = await connection.query(`
            SELECT TABLE_NAME 
            FROM information_schema.TABLES 
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = 'role'
        `, [process.env.MYSQL_DATABASE]);

        if (tableCheck.length === 0) {
            console.log('❌ Table "role" does not exist in the database');
            console.log('\nAvailable tables:');
            const [tables] = await connection.query(`
                SELECT TABLE_NAME 
                FROM information_schema.TABLES 
                WHERE TABLE_SCHEMA = ?
                ORDER BY TABLE_NAME
            `, [process.env.MYSQL_DATABASE]);
            tables.forEach((table, index) => {
                console.log(`  ${index + 1}. ${table.TABLE_NAME}`);
            });
            return;
        }

        // Get table structure
        const [columns] = await connection.query(`
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = 'role'
            ORDER BY ORDINAL_POSITION
        `, [process.env.MYSQL_DATABASE]);

        console.log('📋 Table Structure:');
        console.log('─'.repeat(80));
        columns.forEach(col => {
            const key = col.COLUMN_KEY ? ` [${col.COLUMN_KEY}]` : '';
            const extra = col.EXTRA ? ` (${col.EXTRA})` : '';
            console.log(`  ${col.COLUMN_NAME}: ${col.DATA_TYPE}${key}${extra}`);
        });
        console.log('─'.repeat(80));

        // Get row count
        const [countResult] = await connection.query('SELECT COUNT(*) as count FROM role');
        console.log(`\n📊 Total Rows: ${countResult[0].count}\n`);

        // Query all data from role table
        const [rows] = await connection.query('SELECT * FROM role');

        if (rows.length === 0) {
            console.log('⚠️  No data found in the role table');
        } else {
            console.log('📄 Data from role table:');
            console.log('═'.repeat(80));
            console.table(rows);
            console.log('═'.repeat(80));
            console.log(`\n✅ Retrieved ${rows.length} row(s) from the role table`);
        }

    } catch (error) {
        console.error('\n❌ Query Failed!');
        console.error('Error:', error.message);
        process.exit(1);
    } finally {
        if (connection) {
            await connection.end();
        }
    }
}

queryRoleTable();
