% Family knowledge base (20 facts, 10 rules).

% --- Facts ---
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
male(john).
male(peter).
male(bob).
male(david).
male(frank).
female(susan).
female(mary).
female(alice).
female(carol).
female(emma).

% --- Rules ---
father(X, Y) :- parent(X, Y), male(X).
mother(X, Y) :- parent(X, Y), female(X).
grandparent(X, Z) :- parent(X, Y), parent(Y, Z).
sibling(X, Y) :- parent(P, X), parent(P, Y), X \== Y.
uncle(X, Y) :- sibling(X, P), parent(P, Y), male(X).
aunt(X, Y) :- sibling(X, P), parent(P, Y), female(X).
cousin(X, Y) :- parent(P, X), parent(Q, Y), sibling(P, Q).
ancestor(X, Y) :- parent(X, Y).
ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).
descendant(X, Y) :- ancestor(Y, X).
