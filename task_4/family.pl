
% Facts
% parent(Parent, Child)

parent(john, mary).
parent(john, peter).
parent(susan, mary).
parent(susan, peter).
parent(mary, alice).
parent(mary, bob).
parent(peter, carol).
parent(alice, david).
parent(bob, emma).
parent(carol, frank).

% Rules

grandparent(X, Z) :- parent(X, Y), parent(Y, Z).

sibling(X, Y) :- parent(P, X), parent(P, Y), X \== Y.

ancestor(X, Y) :- parent(X, Y).
ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).
