"""Database storage for scraped data."""

from typing import Dict, Any, List, Optional
from datetime import datetime
import json


class DatabaseStorage:
    """Abstract database storage interface."""

    def __init__(self, connection_string: Optional[str] = None):
        """
        Initialize database storage.

        Args:
            connection_string: Database connection string
        """
        self.connection_string = connection_string
        self.client = None

    def connect(self):
        """Establish database connection."""
        raise NotImplementedError

    def disconnect(self):
        """Close database connection."""
        raise NotImplementedError

    def save(self, collection: str, data: Dict[str, Any]) -> str:
        """
        Save data to collection.

        Args:
            collection: Collection/table name
            data: Data to save

        Returns:
            Document/row ID
        """
        raise NotImplementedError

    def save_batch(self, collection: str, data: List[Dict[str, Any]]) -> List[str]:
        """Save multiple documents."""
        raise NotImplementedError

    def find(self, collection: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find documents matching query."""
        raise NotImplementedError

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Find single document."""
        raise NotImplementedError

    def update(self, collection: str, query: Dict[str, Any], data: Dict[str, Any]):
        """Update documents."""
        raise NotImplementedError

    def delete(self, collection: str, query: Dict[str, Any]):
        """Delete documents."""
        raise NotImplementedError


class PostgreSQLStorage(DatabaseStorage):
    """PostgreSQL storage implementation using psycopg2."""

    def __init__(self, connection_string: str):
        super().__init__(connection_string)
        self.conn = None
        self.cursor = None

    def connect(self):
        """Connect to PostgreSQL."""
        import psycopg2
        self.conn = psycopg2.connect(self.connection_string)
        self.cursor = self.conn.cursor()

    def disconnect(self):
        """Close connection."""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()

    def save(self, collection: str, data: Dict[str, Any]) -> str:
        """Insert a document."""
        data["created_at"] = datetime.now().isoformat()
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["%s"] * len(data))
        query = f"INSERT INTO {collection} ({columns}) VALUES ({placeholders}) RETURNING id"
        self.cursor.execute(query, list(data.values()))
        self.conn.commit()
        return self.cursor.fetchone()[0]

    def save_batch(self, collection: str, data: List[Dict[str, Any]]) -> List[str]:
        """Insert multiple documents."""
        if not data:
            return []

        ids = []
        for item in data:
            item["created_at"] = datetime.now().isoformat()
            columns = ", ".join(item.keys())
            placeholders = ", ".join(["%s"] * len(item))
            query = f"INSERT INTO {collection} ({columns}) VALUES ({placeholders}) RETURNING id"
            self.cursor.execute(query, list(item.values()))
            ids.append(self.cursor.fetchone()[0])

        self.conn.commit()
        return ids

    def find(self, collection: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find documents."""
        columns = "*"
        where = " AND ".join([f"{k} = %s" for k in query.keys()])
        query_str = f"SELECT {columns} FROM {collection} WHERE {where}"
        self.cursor.execute(query_str, list(query.values()))
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in self.cursor.fetchall()]

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Find single document."""
        results = self.find(collection, query)
        return results[0] if results else None


class MongoDBStorage(DatabaseStorage):
    """MongoDB storage implementation."""

    def __init__(self, connection_string: str, database: str):
        super().__init__(connection_string)
        self.database_name = database
        self.db = None

    def connect(self):
        """Connect to MongoDB."""
        from pymongo import MongoClient
        self.client = MongoClient(self.connection_string)
        self.db = self.client[self.database_name]

    def disconnect(self):
        """Close connection."""
        if self.client:
            self.client.close()

    def save(self, collection: str, data: Dict[str, Any]) -> str:
        """Insert a document."""
        data["created_at"] = datetime.now()
        result = self.db[collection].insert_one(data)
        return str(result.inserted_id)

    def save_batch(self, collection: str, data: List[Dict[str, Any]]) -> List[str]:
        """Insert multiple documents."""
        for item in data:
            item["created_at"] = datetime.now()
        result = self.db[collection].insert_many(data)
        return [str(id) for id in result.inserted_ids]

    def find(self, collection: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find documents."""
        return list(self.db[collection].find(query))

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Find single document."""
        return self.db[collection].find_one(query)