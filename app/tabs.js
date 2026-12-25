// 위쪽 탭 4개 바꾸기
(function () {
  const ids = ['sched', 'sub', 'books', 'tools'];
  ids.forEach((k) => {
    document.getElementById('tab-' + k).onclick = () => ids.forEach((j) => {
      document.getElementById('tab-' + j).classList.toggle('on', j === k);
      document.getElementById('panel-' + j).hidden = j !== k;
    });
  });
})();
