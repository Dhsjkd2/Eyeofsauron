var elem = document.querySelector('.grid');
var pckry = new Packery( elem, {
  // options
  itemSelector: '.grid-item',
  gutter: 5,
  percentPosition: true,
  columnWidth: '.grid-sizer'
});

// element argument can be a selector string
//   for an individual element
var pckry = new Packery( '.grid', {
  // options
});