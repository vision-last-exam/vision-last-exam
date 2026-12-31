// Independent brute force via a priority-flood witness forest. Only descendants of a raised cell need relabelling.
#include <vector>
#include <iostream>
#include <algorithm>
#include <queue>
#include <climits>
using namespace std;
using P=pair<int,int>;
int main(){
 int n;cin>>n;int m=n*n;
 vector<int> h(m),lev(m,1e8),p(m,-1),dep(m),lab(m),hit(m,-1);
 vector<vector<int>> adj(m),kids(m);
 priority_queue<P,vector<P>,greater<P>> Q;
 for(int i=0;i<m;i++){
  cin>>h[i];int x=i%n,y=i/n;
  if(!x||!y||x==n-1||y==n-1){lev[i]=h[i];Q.push({h[i],i});}
  if(x)adj[i].push_back(i-1);if(x+1<n)adj[i].push_back(i+1);
  if(y)adj[i].push_back(i-n);if(y+1<n)adj[i].push_back(i+n);
 }
 while(!Q.empty()){
  auto [z,i]=Q.top();Q.pop();if(lev[i]!=z)continue;
  for(int j:adj[i])if(lev[j]>max(z,h[j])){p[j]=i;lev[j]=max(z,h[j]);Q.push({lev[j],j});}
 }
 for(int i=0;i<m;i++)if(p[i]>=0)kids[p[i]].push_back(i);
 int best=INT_MIN;vector<int> winners;
 for(int i=0;i<m;i++)if(p[i]>=0){
  vector<int> sub{i};int delta=-15;h[i]+=15;
  for(int r=0;r<sub.size();r++){
     int u=sub[r];hit[u]=i;lab[u]=INT_MAX;
     for(int v:kids[u])sub.push_back(v);
  }
  for(int u:sub)for(int v:adj[u])if(hit[v]!=i&&lab[u]>max(h[u],lev[v])){
    lab[u]=max(h[u],lev[v]);Q.push({lab[u],u});
  }
  while(!Q.empty()){
    auto [z,u]=Q.top();Q.pop();if(lab[u]!=z)continue;
    for(int v:adj[u])if(hit[v]==i&&lab[v]>max(z,h[v])){lab[v]=max(z,h[v]);Q.push({lab[v],v});}
  }
  for(int u:sub)delta+=lab[u]-lev[u];h[i]-=15;
  if(delta>best){best=delta;winners.clear();}
  if(delta==best)winners.push_back(i);
  cout<<i/n<<" "<<i%n<<" "<<delta<<"\n";
 }
 cerr<<"best "<<best<<" count "<<winners.size()<<endl;
}
