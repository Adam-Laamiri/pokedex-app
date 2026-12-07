"""Learn positive per-channel weights on pretrained embeddings. This is metric
learning, not MobileNet backbone fine-tuning. Train/validation card IDs are disjoint.
Only publish a metric if held-out synthetic retrieval improves; physical validation
is still required. No image uploads, network, or external service calls here.
"""
import numpy as np

def normalize(x):
    x=np.asarray(x,dtype=np.float32)
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)

def accuracy(q,labels,refs,weights):
    scale=np.sqrt(weights)
    q=normalize(q*scale);r=normalize(refs*scale)
    correct=0
    for start in range(0,len(q),32):
        guess=np.argmax(q[start:start+32]@r.T,axis=1)
        correct+=int(np.sum(guess==labels[start:start+32]))
    return correct/len(q) if len(q) else 0.0

def fit_metric(refs,augmented,labels,seed=90210):
    refs=normalize(refs);q=normalize(augmented);labels=np.asarray(labels,dtype=int)
    ids=np.unique(labels);dim=refs.shape[1];ones=np.ones(dim,dtype=np.float32)
    if len(ids)<40:return None,{'reason':'Need at least 40 distinct augmented card IDs'}
    rng=np.random.default_rng(seed);rng.shuffle(ids);val_ids=ids[:max(10,len(ids)//4)];train_ids=ids[len(val_ids):]
    train=np.isin(labels,train_ids);val=np.isin(labels,val_ids)
    # Hard negatives are drawn only from train cards, never validation card IDs.
    tq=q[train];tl=labels[train];pool=refs[train_ids];sim=tq@pool.T
    sim[tl[:,None]==train_ids[None,:]]=-np.inf
    order=np.argsort(sim,axis=1)[:,-min(5,len(train_ids)-1):]
    neg=pool[order];pos=refs[tl]
    diff=((tq[:,None,:]-pos[:,None,:])**2-(tq[:,None,:]-neg)**2).reshape(-1,dim)
    w=ones.copy()
    for _ in range(100):
        z=np.clip(10*(diff@w+.02),-30,30);p=1/(1+np.exp(-z))
        grad=10*(p@diff)/len(diff)+.0001*(w-1)
        w=np.clip(w-12*grad,.25,4)
    baseline=accuracy(q[val],labels[val],refs,ones);learned=accuracy(q[val],labels[val],refs,w)
    report={'train_cards':len(train_ids),'validation_cards':len(val_ids),'validation_queries':int(val.sum()),'baseline_top1':baseline,'learned_top1':learned,'metric_selected':bool(learned>baseline),'synthetic_only':True}
    return (w.tolist() if learned>baseline else None),report
