const express = require('express');
const controller = require('../controllers/products');

const router = express.Router();

router.get('/', controller.getProducts);
router.post('/', controller.addProduct);

router.get('/:id', controller.getProductById);
router.put('/:id', controller.updateProduct);
router.delete('/:id', controller.deleteProduct);

module.exports = router;
