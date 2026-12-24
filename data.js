// 가상 데이터만. 실제 학생 이름·연락처 없음.
window.HRAData = {
  assignments: [
    { id: 'biz-0130', activity: '기업실무', title: '우리가 만드는 HRA', deadline: '2027-01-25', kind: 'both' },
    { id: 'book-0116', activity: '경영서', title: '린 스타트업', deadline: '2027-01-11', kind: 'both' },
    { id: 'classic-0123', activity: '고전', title: '리바이어던', deadline: '2027-01-18', kind: 'both' },
    { id: 'essay-0123', activity: '에세이', title: '리바이어던', deadline: '2027-01-18', kind: 'text' },
  ],
  questions: [
    { id: 'q1', aid: 'biz-0130', text: '발표자료도 텍스트랑 같이 내야 하나요?', answer: '네, 텍스트와 PPT를 같은 마감까지 각각 메일로 보내요.', by: '학생A' },
    { id: 'q2', aid: 'biz-0130', text: '텍스트 분량은 몇 쪽인가요?', answer: '', by: '학생B' },
    { id: 'q3', aid: 'biz-0130', text: 'GitHub PR 링크는 어디에 적나요?', answer: '발표자료 마지막 장과 텍스트 끝에 적어 주세요.', by: '학생C' },
    { id: 'q4', aid: 'biz-0130', text: '시연은 영상으로 대신해도 되나요?', answer: '', by: '학생D' },
    { id: 'q5', aid: 'biz-0130', text: '조원 모두 발표해야 하나요?', answer: '조마다 발표자 한 명이에요.', by: '학생E' },
    { id: 'q6', aid: 'book-0116', text: '맡은 장만 쓰면 되나요?', answer: '네, 조 안에서 나눈 부분만 써요.', by: '학생F' },
    { id: 'q7', aid: 'classic-0123', text: '고전 텍스트 분량은 A4 몇 장인가요?', answer: 'A4 10쪽 안팎이에요(10pt 맑은 고딕).', by: '학생G' },
  ],
};
