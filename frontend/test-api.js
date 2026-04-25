// Quick test of API communication
const API_BASE = 'http://localhost:8002';

async function test() {
  console.log('1. Testing register...');
  const regRes = await fetch(`${API_BASE}/api/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      email: 'debug@test.com', 
      password: 'test123', 
      full_name: 'Debug Test' 
    })
  });
  const regData = await regRes.json();
  console.log('Register:', regRes.ok ? 'OK' : 'FAILED', regData.email || regData.detail);
  
  console.log('\n2. Testing login...');
  const loginRes = await fetch(`${API_BASE}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: 'debug@test.com', password: 'test123' })
  });
  const loginData = await loginRes.json();
  console.log('Login:', loginRes.ok ? 'OK' : 'FAILED', loginData.access_token ? 'Token obtained' : loginData.detail);
  
  if (loginData.access_token) {
    const token = loginData.access_token;
    
    console.log('\n3. Testing getMe...');
    const meRes = await fetch(`${API_BASE}/api/auth/me`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    const meData = await meRes.json();
    console.log('GetMe:', meRes.ok ? 'OK' : 'FAILED', meData.email || meData.detail);
    
    console.log('\n4. Testing createProfile...');
    const profileRes = await fetch(`${API_BASE}/api/profiles`, {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}` 
      },
      body: JSON.stringify({
        name: 'Debug Profile',
        personal_info: { first_name: 'Debug', last_name: 'Test', email: 'debug@test.com', phone: '555-0000' },
        skills: ['JavaScript', 'TypeScript']
      })
    });
    const profileData = await profileRes.json();
    console.log('CreateProfile:', profileRes.ok ? 'OK' : 'FAILED', profileData.name || profileData.detail);
    
    console.log('\n5. Testing listProfiles...');
    const listRes = await fetch(`${API_BASE}/api/profiles`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    const listData = await listRes.json();
    console.log('ListProfiles:', listRes.ok ? 'OK' : 'FAILED', `Found ${Array.isArray(listData) ? listData.length : 'error'} profiles`);
    
    console.log('\n6. Testing listBlueprints...');
    const bpRes = await fetch(`${API_BASE}/api/blueprints`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    const bpData = await bpRes.json();
    console.log('ListBlueprints:', bpRes.ok ? 'OK' : 'FAILED', `Found ${Array.isArray(bpData) ? bpData.length : 'error'} blueprints`);
  }
}

test().catch(console.error);
