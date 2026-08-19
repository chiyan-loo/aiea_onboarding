# Task 4

This is outdated as of this commit

I set my Swi Prolog environment in the tasks before hand. In this task, I simply created a job.pl file and wrote 10 fact assigning a person to a job, and then I wrote a rule identify if someone is homeless based on their job. Finally, I ran the following query.

```bash
swipl job.pl
?-  findall(X, homeless(X), L).
```

### Github

https://github.com/chiyan-loo/aiea_onboarding
