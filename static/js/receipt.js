// Right after an order is placed, start the PDF download once.
const receipt = document.getElementById('receipt');
if (receipt && receipt.hasAttribute('data-auto')) receipt.click();