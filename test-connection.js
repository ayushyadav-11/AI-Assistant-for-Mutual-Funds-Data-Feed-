#!/usr/bin/env node

/**
 * MySQL Connection Test Script
 * 
 * This script tests the connection to your MySQL database
 * and verifies that all credentials are correct.
 */

import mysql from 'mysql2/promise';
import dotenv from 'dotenv';

// Load environment variables
dotenv.config();

async function testConnection() {
    console.log('🔍 Testing MySQL Connection...\n');
    console.log('Configuration:');
    console.log(`  Host: ${process.env.MYSQL_HOST}`);
    console.log(`  Port: ${process.env.MYSQL_PORT}`);
    console.log(`  Database: ${process.env.MYSQL_DATABASE}`);
    console.log(`  User: ${process.env.MYSQL_USER}`);
    console.log(`  Password: ${'*'.repeat(process.env.MYSQL_PASSWORD?.length || 0)}\n`);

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

        console.log('✅ Successfully connected to MySQL!\n');

        // Test 1: Get MySQL version
        const [versionRows] = await connection.query('SELECT VERSION() as version');
        console.log(`📊 MySQL Version: ${versionRows[0].version}`);

        // Test 2: Get database name
        const [dbRows] = await connection.query('SELECT DATABASE() as db_name');
        console.log(`📁 Current Database: ${dbRows[0].db_name}`);

        // Test 3: Count tables
        const [tableRows] = await connection.query(`
            SELECT COUNT(*) as table_count 
            FROM information_schema.TABLES 
            WHERE TABLE_SCHEMA = ?
        `, [process.env.MYSQL_DATABASE]);
        console.log(`📋 Total Tables: ${tableRows[0].table_count}`);

        // Test 4: List all tables
        const [tables] = await connection.query(`
            SELECT TABLE_NAME, TABLE_ROWS, ENGINE
            FROM information_schema.TABLES 
            WHERE TABLE_SCHEMA = ?
            ORDER BY TABLE_NAME
        `, [process.env.MYSQL_DATABASE]);

        if (tables.length > 0) {
            console.log('\n📚 Tables in database:');
            tables.forEach((table, index) => {
                console.log(`  ${index + 1}. ${table.TABLE_NAME} (${table.TABLE_ROWS || 0} rows, ${table.ENGINE})`);
            });
        } else {
            console.log('\n⚠️  No tables found in database');
        }

        console.log('\n🎉 ALL TESTS PASSED!');
        console.log('✅ Your MySQL database is ready to use with the MCP server\n');

    } catch (error) {
        console.error('\n❌ Connection Failed!');
        console.error('Error:', error.message);
        console.error('\n💡 Troubleshooting:');
        console.error('  1. Check if MySQL server is running');
        console.error('  2. Verify credentials in .env file');
        console.error('  3. Ensure database exists');
        console.error('  4. Check firewall settings');
        console.error('  5. Verify user has proper permissions\n');
        process.exit(1);
    } finally {
        if (connection) {
            await connection.end();
        }
    }
}

testConnection();
