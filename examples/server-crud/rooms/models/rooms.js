const db = require('../util/database');

module.exports = class Room {
  constructor(name, capacity) {
    this.name = name;
    this.capacity = capacity;
  }

  async save() {
    const [result] = await db.execute(
      'INSERT INTO rooms (name, capacity) VALUES (?, ?)',
      [this.name, this.capacity]
    );
    return result;
  }

  static async getAll() {
    const [rows] = await db.execute('SELECT * FROM rooms');
    return rows;
  }

  static async getById(id) {
    const [rows] = await db.execute(
      'SELECT * FROM rooms WHERE id = ?', [id]
    );
    return rows[0];
  }

  static async getByCapacity(capacity) {
    const [rows] = await db.execute(
      'SELECT * FROM rooms WHERE capacity = ?', [capacity]
    );
    return rows;
  }

  static async update(id, name, capacity) {
    const [result] = await db.execute(
      `UPDATE rooms SET name = ?, capacity = ? WHERE id = ?`,
      [name, capacity, id]
    );
    return result;
  }

  static async delete(id) {
    const [result] = await db.execute(
      'DELETE FROM rooms WHERE id = ?', [id]
    );
    return result;
  }
};
