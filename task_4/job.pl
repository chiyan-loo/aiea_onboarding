
% Facts
% job(Person, Job)

job(chiyan, unemployed).
job(yusef, unemployed).
job(john, writer).
job(jimmy, mcdonalds).
job(kevin, kfc).
job(johnathon, engineer).
job(lebron, athlete).
job(ronaldo, athlete).
job(mostafa, teacher).
job(kakar, priest).

% Rules
homeless(P) :- job(P, unemployed).

