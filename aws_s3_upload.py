import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError


# checking credentials
def check_credentials():
    sts = boto3.client('sts')
    try:
        identity = sts.get_caller_identity()
        print('Authenticated as:', identity.get('Arn'))
        return True
    except NoCredentialsError:
        print('No AWS credentials found. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY or configure the AWS CLI.')
        return False
    except PartialCredentialsError:
        print('Incomplete AWS credentials found. Check your AWS configuration.')
        return False
    except ClientError as e:
        # Could be invalid credentials or access denied
        code = e.response.get('Error', {}).get('Code')
        print(f'AWS ClientError when checking credentials: {code} - {e}')
        return False


if not check_credentials():
    raise SystemExit('Authentication failed. Exiting.')


# Create an S3 client
s3_client = boto3.client('s3')


# List all buckets
response = s3_client.list_buckets()
buckets = response.get('Buckets', [])
print('Existing buckets:')
for i, bucket in enumerate(buckets, start=1):
    print(f'{i}. {bucket["Name"]}')
if not buckets:
    print('No buckets found.')
    print('You will need to create a new bucket.')
    choice_int = 0
else:
    choice = input('Select a bucket by number, or 0 to create a new one: ').strip()
    try:
        choice_int = int(choice)
    except ValueError:
        print('Invalid selection, defaulting to create a new bucket.')
        choice_int = 0
if choice_int == 0:
    # Create a new bucket with retry on name errors
    session = boto3.session.Session()
    region = session.region_name
    while True:
        new_name = input('Enter new bucket name (or type "cancel" to exit): ').strip()
        if not new_name:
            print('Bucket name cannot be empty. Try again.')
            continue
        if new_name.lower() == 'cancel':
            print('Bucket creation cancelled.')
            raise SystemExit(0)
        try:
            if not region or region == 'us-east-1':
                s3_client.create_bucket(Bucket=new_name)
            else:
                s3_client.create_bucket(Bucket=new_name, CreateBucketConfiguration={'LocationConstraint': region})
            print(f'Created bucket: {new_name}')
            bucket_name = new_name
            break
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code in ('BucketAlreadyExists', 'BucketAlreadyOwnedByYou'):
                print(f'Bucket name "{new_name}" is already taken. Choose a different name.')
                continue
            elif error_code == 'InvalidBucketName':
                print(f'Invalid bucket name: "{new_name}". Bucket names must follow S3 naming rules.')
                continue
            elif error_code == 'AccessDenied':
                print('Access denied when attempting to create the bucket. Check your IAM permissions.')
                raise
            else:
                print(f'Failed to create bucket: {e}')
                raise
else:
    idx = choice_int - 1
    if 0 <= idx < len(buckets):
        bucket_name = buckets[idx]['Name']
    else:
        print('Selection out of range. Exiting.')
        raise SystemExit(1)


# Bucket Connect (resource)
s3 = boto3.resource('s3')
bucket = s3.Bucket(bucket_name)

# Accept file path from user
file_path = input('Enter the file path to upload: ').strip()
file_key = file_path.split('\\')[-1]

# Upload a file
try:
    bucket.upload_file(file_path, file_key)
    print(f'Uploaded {file_key} to bucket {bucket_name}')
except ClientError as e:
    print(f'Failed to upload file: {e}')
    raise

# List objects in the bucket
for obj in bucket.objects.all():
    print(f'Object Key: {obj.key}')