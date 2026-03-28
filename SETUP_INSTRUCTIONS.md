# 📖 MySQL MCP Server - Complete Setup Instructions

This guide will walk you through setting up the MySQL MCP Server for Antigravity.

---

## 📋 Prerequisites

Before you begin, ensure you have:

1. **Node.js** (v16 or higher)
   - Check: `node --version`
   - Download: https://nodejs.org/

2. **MySQL Server** (v5.7 or higher)
   - Check: `mysql --version`
   - Download: https://dev.mysql.com/downloads/mysql/

3. **A MySQL Database** with some tables
   - You should have database credentials (host, port, username, password)

---

## 🚀 Step-by-Step Setup

### Step 1: Configure Database Credentials

1. Open the `.env` file in this directory
2. Update with your MySQL credentials:

```env
MYSQL_HOST=localhost          # Your MySQL host
MYSQL_PORT=3306              # Your MySQL port (default: 3306)
MYSQL_DATABASE=your_db_name  # Your database name
MYSQL_USER=root              # Your MySQL username
MYSQL_PASSWORD=your_password # Your MySQL password
```

**Example:**
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=ecommerce_db
MYSQL_USER=root
MYSQL_PASSWORD=MySecurePass123
```

---

### Step 2: Install Dependencies

Open a terminal in this directory and run:

```bash
npm install
```

This will install:
- `@modelcontextprotocol/sdk` - MCP protocol implementation
- `mysql2` - MySQL database driver
- `dotenv` - Environment variable management

---

### Step 3: Test the Connection

Run the test script to verify everything is working:

```bash
npm test
```

**Expected Output:**
```
🔍 Testing MySQL Connection...

Configuration:
  Host: localhost
  Port: 3306
  Database: ecommerce_db
  User: root
  Password: ****

✅ Successfully connected to MySQL!

📊 MySQL Version: 8.0.35
📁 Current Database: ecommerce_db
📋 Total Tables: 5

📚 Tables in database:
  1. users (150 rows, InnoDB)
  2. products (500 rows, InnoDB)
  3. orders (1200 rows, InnoDB)
  4. categories (25 rows, InnoDB)
  5. reviews (800 rows, InnoDB)

🎉 ALL TESTS PASSED!
✅ Your MySQL database is ready to use with the MCP server
```

**If you see errors:**
- ❌ Connection refused → MySQL server is not running
- ❌ Access denied → Wrong username or password
- ❌ Unknown database → Database doesn't exist
- ❌ Host not found → Wrong host address

---

### Step 4: Configure Antigravity

1. **Locate your Antigravity MCP config file:**
   ```
   C:\Users\acer\.gemini\antigravity\mcp_config.json
   ```

2. **Open the file** in a text editor

3. **Add the MySQL server configuration:**

   Copy the content from `antigravity-config.json` in this directory.

   Your `mcp_config.json` should look like this:

   ```json
   {
     "mcpServers": {
       "mysql-database": {
         "command": "node",
         "args": [
           "C:\\Users\\acer\\.gemini\\antigravity\\scratch\\mysql-mcp-final\\server.js"
         ],
         "env": {}
       }
     }
   }
   ```

   **Note:** If you already have other MCP servers configured, just add the `mysql-database` entry to the existing `mcpServers` object.

4. **Save the file**

---

### Step 5: Restart Antigravity

1. **Close Antigravity** completely
2. **Restart Antigravity**
3. Wait for it to fully load

---

### Step 6: Test with Antigravity

Try these natural language queries:

**Basic Discovery:**
```
"What tables are in my MySQL database?"
```

**Table Details:**
```
"Describe the users table"
```

**View Data:**
```
"Show me 10 rows from the products table"
```

**Custom Query:**
```
"How many orders are there in total?"
```

**Schema Analysis:**
```
"Analyze my entire database schema"
```

---

## 🎯 What the MCP Server Can Do

### 1. List All Tables
- Shows all tables in your database
- Includes row counts and sizes
- Shows storage engine information

### 2. Describe Tables
- Complete column information
- Data types and constraints
- Primary and foreign keys
- Indexes
- Sample data

### 3. Query Data
- Execute custom SELECT queries
- View sample data from tables
- Filter and sort results

### 4. Analyze Schema
- Complete database overview
- Table relationships
- Foreign key constraints
- Database statistics

---

## 🔒 Security Notes

### What's Protected:
- ✅ Only SELECT queries allowed
- ✅ No DELETE, UPDATE, INSERT, or DROP
- ✅ Parameterized queries prevent SQL injection
- ✅ Credentials stored in .env (not in code)

### Best Practices:
1. **Never commit .env file** to version control
2. **Use read-only database user** if possible
3. **Limit database permissions** to only what's needed
4. **Keep credentials secure**

---

## 🐛 Troubleshooting

### Issue: "Cannot find module '@modelcontextprotocol/sdk'"
**Solution:** Run `npm install` in the project directory

### Issue: "Error: connect ECONNREFUSED"
**Solution:** 
- Check if MySQL server is running
- Verify host and port in .env file
- Try: `mysql -h localhost -u root -p`

### Issue: "Access denied for user"
**Solution:**
- Check username and password in .env
- Verify user has permissions to access the database
- Try connecting manually with mysql client

### Issue: "Unknown database"
**Solution:**
- Verify database name in .env
- Create the database if it doesn't exist
- Check database exists: `SHOW DATABASES;`

### Issue: "Antigravity doesn't see the MCP server"
**Solution:**
- Check the path in antigravity-config.json is correct
- Ensure you restarted Antigravity after config change
- Check Antigravity logs for errors
- Verify Node.js is in your system PATH

---

## 📊 Example Queries

### Get table information:
```
"What columns are in the users table?"
"Show me the structure of the orders table"
"What indexes does the products table have?"
```

### View data:
```
"Show me the first 20 users"
"Display recent orders"
"What products cost more than $100?"
```

### Analyze relationships:
```
"What tables are related to users?"
"Show me all foreign keys in the database"
"What's the relationship between orders and products?"
```

### Statistics:
```
"How many rows are in each table?"
"What's the total size of my database?"
"Which table has the most rows?"
```

---

## 🎉 Success!

If you've completed all steps and can query your database through Antigravity, you're all set!

**Next Steps:**
- Explore your database using natural language
- Try complex queries
- Analyze your schema
- Discover relationships between tables

**Need Help?**
- Check the README.md for more examples
- Review the troubleshooting section above
- Test the connection with `npm test`

---

## 🔄 Updating the Server

If you need to update the server:

1. **Pull latest changes** (if using git)
2. **Run:** `npm install` to update dependencies
3. **Restart Antigravity**

---

## 📝 Configuration Reference

### Environment Variables (.env)

| Variable | Description | Example |
|----------|-------------|---------|
| MYSQL_HOST | MySQL server hostname | localhost |
| MYSQL_PORT | MySQL server port | 3306 |
| MYSQL_DATABASE | Database name | my_database |
| MYSQL_USER | MySQL username | root |
| MYSQL_PASSWORD | MySQL password | MyPassword123 |

### Antigravity Config (mcp_config.json)

```json
{
  "mcpServers": {
    "mysql-database": {
      "command": "node",
      "args": ["path/to/server.js"],
      "env": {}
    }
  }
}
```

---

**Happy Database Exploring! 🚀**
