// DON'T DO THIS: a copy of models/product.js for the SQL-injection demo.
// Only getByCategory differs: it concatenates the input instead of passing it as a parameter.
const db = require('../util/database');

module.exports = class Product {
  constructor(name, price, category) {
    this.name = name;
    this.price = price;
    this.category = category;
  }

  async save() {
    const [result] = await db.execute(
      'INSERT INTO products (name, price, category) VALUES (?, ?, ?)',
      [this.name, this.price, this.category]
    );
    return result;
  }

  static async getAll() {
    const [rows] = await db.execute('SELECT * FROM products');
    return rows;
  }

  static async getById(id) {
    const [rows] = await db.execute(
      'SELECT * FROM products WHERE id = ?', [id]
    );
    return rows[0];
  }

  static async getByCategory(category) {
    // ❌ user input glued into the SQL text
    const [rows] = await db.execute(
      "SELECT * FROM products WHERE category = '" + category + "'"
    );
    return rows;
  }

  static async update(id, name, price, category) {
    const [result] = await db.execute(
      `UPDATE products
       SET name = ?, price = ?, category = ?
       WHERE id = ?`,
      [name, price, category, id]
    );
    return result;
  }

  static async delete(id) {
    const [result] = await db.execute(
      'DELETE FROM products WHERE id = ?', [id]
    );
    return result;
  }
};
