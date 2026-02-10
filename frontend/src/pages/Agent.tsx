import { useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ScrollArea } from '@/components/ui/scroll-area';
import { agentApi } from '@/lib/api';
import { AgentLog } from '@/types';
import { 
  Brain, RefreshCw, Loader2, FileText, Mail, Users,
  Play, Terminal, Activity, Sparkles
} from 'lucide-react';
import { toast } from 'sonner';

export default function Agent() {
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [memories, setMemories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const fetchData = async () => {
    try {
      const [logsRes, memoriesRes] = await Promise.all([
        agentApi.getThinkingLogs(20),
        agentApi.getMemories(undefined, 10),
      ]);
      setLogs(logsRes.data);
      setMemories(memoriesRes.data);
    } catch (error) {
      console.error('Failed to fetch agent data:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleGenerateReport = async () => {
    setGenerating(true);
    try {
      const response = await agentApi.generateWeeklyReport();
      if (response.data.success) {
        toast.success('Weekly report generated successfully');
        fetchData();
      } else {
        toast.error(response.data.error || 'Failed to generate report');
      }
    } catch (error) {
      console.error('Failed to generate report:', error);
      toast.error('Failed to generate report');
    } finally {
      setGenerating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">AI Agent</h1>
          <p className="text-slate-600 mt-1">Monitor and control your business automation agent</p>
        </div>
        
        <Button 
          variant="outline" 
          onClick={fetchData}
        >
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-4">
              <div className="h-12 w-12 rounded-full bg-green-100 flex items-center justify-center">
                <Sparkles className="h-6 w-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-slate-500">Agent Status</p>
                <p className="text-lg font-semibold text-green-600">Active</p>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-4">
              <div className="h-12 w-12 rounded-full bg-blue-100 flex items-center justify-center">
                <Activity className="h-6 w-6 text-blue-600" />
              </div>
              <div>
                <p className="text-sm text-slate-500">Actions Today</p>
                <p className="text-lg font-semibold">{logs.filter(l => 
                  new Date(l.created_at).toDateString() === new Date().toDateString()
                ).length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-4">
              <div className="h-12 w-12 rounded-full bg-purple-100 flex items-center justify-center">
                <Brain className="h-6 w-6 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-slate-500">Memories</p>
                <p className="text-lg font-semibold">{memories.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-4">
              <div className="h-12 w-12 rounded-full bg-orange-100 flex items-center justify-center">
                <Terminal className="h-6 w-6 text-orange-600" />
              </div>
              <div>
                <p className="text-sm text-slate-500">Total Logs</p>
                <p className="text-lg font-semibold">{logs.length}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-4">
            <Button onClick={handleGenerateReport} disabled={generating}>
              {generating ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <FileText className="mr-2 h-4 w-4" />
              )}
              Generate Weekly Report
            </Button>
            <Button variant="outline">
              <Mail className="mr-2 h-4 w-4" />
              Check Emails
            </Button>
            <Button variant="outline">
              <Users className="mr-2 h-4 w-4" />
              Sync Contacts
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Tabs */}
      <Tabs defaultValue="logs" className="space-y-4">
        <TabsList>
          <TabsTrigger value="logs">
            <Terminal className="mr-2 h-4 w-4" />
            Activity Logs
          </TabsTrigger>
          <TabsTrigger value="memories">
            <Brain className="mr-2 h-4 w-4" />
            Memories
          </TabsTrigger>
        </TabsList>

        <TabsContent value="logs">
          <Card>
            <CardHeader>
              <CardTitle>AI Activity Logs</CardTitle>
            </CardHeader>
            <CardContent>
              <ScrollArea className="h-[500px]">
                <div className="space-y-4">
                  {logs.map((log) => (
                    <div 
                      key={log.id} 
                      className="p-4 rounded-lg bg-slate-50 border border-slate-100"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center space-x-2">
                          <Badge variant="secondary">{log.activity_type}</Badge>
                          <span className="text-sm text-slate-500">
                            {new Date(log.created_at).toLocaleString()}
                          </span>
                        </div>
                      </div>
                      
                      <p className="text-sm text-slate-700 mb-3">
                        {log.description}
                      </p>
                      
                      {log.ai_thinking && (
                        <div className="p-3 bg-slate-900 rounded text-xs text-slate-300 font-mono">
                          <div className="flex items-center text-slate-500 mb-2">
                            <Brain className="mr-1 h-3 w-3" />
                            AI Thinking Process
                          </div>
                          <pre className="whitespace-pre-wrap overflow-x-auto">
                            {log.ai_thinking}
                          </pre>
                        </div>
                      )}
                      
                      {log.metadata && Object.keys(log.metadata).length > 0 && (
                        <div className="mt-2 p-2 bg-white rounded text-xs">
                          <span className="text-slate-500">Metadata:</span>
                          <pre className="mt-1 text-slate-600">
                            {JSON.stringify(log.metadata, null, 2)}
                          </pre>
                        </div>
                      )}
                    </div>
                  ))}
                  
                  {!logs.length && (
                    <div className="text-center py-8 text-slate-500">
                      <Terminal className="mx-auto h-12 w-12 mb-4 opacity-50" />
                      <p>No activity logs yet</p>
                    </div>
                  )}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="memories">
          <Card>
            <CardHeader>
              <CardTitle>Agent Memories</CardTitle>
              <CardDescription>
                Long-term memory storage for context-aware responses
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ScrollArea className="h-[500px]">
                <div className="space-y-4">
                  {memories.map((memory) => (
                    <div 
                      key={memory.id} 
                      className="p-4 rounded-lg bg-slate-50 border border-slate-100"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <Badge variant="outline">
                          {memory.metadata?.type || 'general'}
                        </Badge>
                        <span className="text-xs text-slate-500">
                          {memory.metadata?.created_at 
                            ? new Date(memory.metadata.created_at).toLocaleString()
                            : ''
                          }
                        </span>
                      </div>
                      
                      <p className="text-sm text-slate-700">
                        {memory.content}
                      </p>
                      
                      {memory.metadata && (
                        <div className="mt-2 text-xs text-slate-500">
                          {Object.entries(memory.metadata)
                            .filter(([key]) => !['type', 'created_at', 'user_id'].includes(key))
                            .map(([key, value]) => (
                              <span key={key} className="mr-3">
                                <span className="font-medium">{key}:</span> {String(value)}
                              </span>
                            ))
                          }
                        </div>
                      )}
                    </div>
                  ))}
                  
                  {!memories.length && (
                    <div className="text-center py-8 text-slate-500">
                      <Brain className="mx-auto h-12 w-12 mb-4 opacity-50" />
                      <p>No memories stored yet</p>
                      <p className="text-sm mt-1">
                        The agent will build memories as it processes emails and interactions
                      </p>
                    </div>
                  )}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
